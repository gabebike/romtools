"""Correlaciona cada palabra de la WRAM con la ALTURA del balón.

Altura = y_sombra - y_balón (px), medida del PNG en los frames donde ambos se
detectan.  Se barre toda la WRAM (65536 palabras) y se listan las de mayor
correlación de Pearson, tanto en 16 bits con signo como sin signo, y también
las de mayor correlación con la *segunda diferencia* (gravedad).
"""
import struct
from pathlib import Path

import numpy as np
from PIL import Image

CARP = Path(r"R:\Documents\Mesen2\LuaScriptData\fisica2")
PASO = 4 + 131072
AMARILLO = (189, 173, 0)


def detectar():
    alt = {}
    for f in range(2600, 3000):
        p = CARP / f"f{f:05d}.png"
        if not p.exists():
            continue
        im = np.asarray(Image.open(p).convert("RGB"), dtype=np.int16)
        m = ((im[:, :, 0] == AMARILLO[0]) & (im[:, :, 1] == AMARILLO[1])
             & (im[:, :, 2] == AMARILLO[2]))
        ys, xs = np.nonzero(m)
        if len(xs) == 0 or len(xs) > 40:
            continue
        bx, by = xs.mean(), ys.mean()
        neg = (im.sum(axis=2) == 0)
        ys2, xs2 = np.nonzero(neg)
        sel = (np.abs(xs2 - bx) < 26) & (ys2 > by + 2) & (ys2 < by + 70)
        if sel.sum() < 3:
            continue
        alt[f] = float(ys2[sel].mean() - by)
    return alt


def main():
    alt = detectar()
    bw = (CARP / "wram.bin").read_bytes()
    nb = len(bw) // PASO
    frames = []
    W = np.zeros((nb, 65536), dtype=np.int16)
    for i in range(nb):
        off = i * PASO
        frames.append(struct.unpack_from("<I", bw, off)[0])
        W[i] = np.frombuffer(bw, dtype="<i2", count=65536, offset=off + 4)
    frames = np.array(frames)

    idx = [i for i, f in enumerate(frames) if f in alt]
    h = np.array([alt[frames[i]] for i in idx], dtype=np.float64)
    print(f"{len(idx)} frames con altura medida; altura {h.min():.1f}..{h.max():.1f}")

    A = W[idx].astype(np.float64)
    A = A - A.mean(axis=0)
    hz = h - h.mean()
    den = np.sqrt((A * A).sum(axis=0) * (hz * hz).sum()) + 1e-9
    r = (A * hz[:, None]).sum(axis=0) / den
    orden = np.argsort(-np.abs(r))[:20]
    print("\nmejor correlacion con la altura:")
    for a in orden:
        print(f"  ${a * 2:04X}  r={r[a]:+.3f}  valores {W[idx, a].min()}..{W[idx, a].max()}"
              f"  primeros {W[idx[:12], a].tolist()}")

    # segunda diferencia (gravedad) — firma de vuelo parabólico
    d2 = np.zeros_like(h)
    d2[1:-1] = h[2:] - 2 * h[1:-1] + h[:-2]
    d2 = d2 - d2.mean()
    den2 = np.sqrt((A * A).sum(axis=0) * (d2 * d2).sum()) + 1e-9
    r2 = (A * d2[:, None]).sum(axis=0) / den2
    orden2 = np.argsort(-np.abs(r2))[:10]
    print("\nmejor correlacion con la segunda diferencia:")
    for a in orden2:
        print(f"  ${a * 2:04X}  r={r2[a]:+.3f}")


if __name__ == "__main__":
    main()
