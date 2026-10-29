"""Identifica la posicion de la pelota en la WRAM por correlacion con el pixel.

1) detecta la pelota (amarillo 189,173,0) en cada PNG
2) para cada palabra de 16 bits de la WRAM completa busca w - x_pantalla
   (o w - y_pantalla) constante: asi se encuentra la variable aunque use
   otro origen de coordenadas.
"""
import struct
from pathlib import Path

import numpy as np
from PIL import Image

CARP = Path(r"K:\Documents\Mesen2\LuaScriptData\fisica2")
AMARILLO = (189, 173, 0)


def lee_wram():
    datos = (CARP / "wram.bin").read_bytes()
    paso = 4 + 131072
    n = len(datos) // paso
    frames = np.zeros(n, dtype=np.int64)
    w = np.zeros((n, 131072), dtype=np.uint8)
    for i in range(n):
        off = i * paso
        frames[i] = struct.unpack_from("<I", datos, off)[0]
        w[i] = np.frombuffer(datos, dtype=np.uint8, count=131072, offset=off + 4)
    return frames, w


def detecta(fr):
    xs = np.full(len(fr), -1.0)
    ys = np.full(len(fr), -1.0)
    npx = np.zeros(len(fr), dtype=int)
    for i, f in enumerate(fr):
        p = CARP / f"f{f:05d}.png"
        if not p.exists():
            continue
        im = np.asarray(Image.open(p).convert("RGB"), dtype=np.int16)
        m = (im[:, :, 0] == AMARILLO[0]) & (im[:, :, 1] == AMARILLO[1]) & (im[:, :, 2] == AMARILLO[2])
        yy, xx = np.nonzero(m)
        npx[i] = len(xx)
        if 8 <= len(xx) <= 24:          # la pelota mide 12 px
            xs[i] = xx.mean()
            ys[i] = yy.mean()
    return xs, ys, npx


def main():
    fr, w = lee_wram()
    print(f"{len(fr)} frames {fr[0]}..{fr[-1]}")
    xs, ys, npx = detecta(fr)
    vis = xs >= 0
    print(f"pelota detectada en {vis.sum()}/{len(fr)} frames; px distintos: "
          f"{sorted(set(npx.tolist()))[:10]}")
    print("primeros 20:", [(int(fr[i]), round(xs[i], 1), round(ys[i], 1)) for i in np.nonzero(vis)[0][:20]])

    # solo frames con pelota y sin huecos
    idx = np.nonzero(vis)[0]
    if len(idx) < 30:
        print("muy pocos frames con pelota")
        return
    X = xs[idx]
    Y = ys[idx]
    W = w[idx]

    pal = (W[:, 0::2].astype(np.int32)) | (W[:, 1::2].astype(np.int32) << 8)
    # palabras grandes -> restar 65536 si el valor es enorme no cambia la resta
    mejores = []
    for j in range(pal.shape[1]):
        col = pal[:, j]
        if col.min() == col.max():
            continue
        dx = col - X
        dy = col - Y
        if dx.min() == dx.max():
            mejores.append((0, j * 2, int(dx.min()), "x"))
        if dy.min() == dy.max():
            mejores.append((0, j * 2, int(dy.min()), "y"))
    print(f"\npalabras con offset constante a la pelota: {len(mejores)}")
    for _, off, k, eje in mejores[:40]:
        print(f"  ${off:05X}  eje={eje}  offset={k}")

    # correlacion lineal (por si hay escala)
    print("\nmejores correlaciones (|r|>0.97):")
    Xc = X - X.mean()
    Yc = Y - Y.mean()
    res = []
    for j in range(pal.shape[1]):
        col = pal[:, j].astype(np.float64)
        if col.std() == 0:
            continue
        rx = np.corrcoef(col, X)[0, 1]
        ry = np.corrcoef(col, Y)[0, 1]
        if abs(rx) > 0.97:
            res.append((abs(rx), j * 2, "x", rx, col.min(), col.max()))
        if abs(ry) > 0.97:
            res.append((abs(ry), j * 2, "y", ry, col.min(), col.max()))
    res.sort(reverse=True)
    for _, off, eje, r, lo, hi in res[:30]:
        print(f"  ${off:05X} eje={eje} r={r:+.4f} rango {int(lo)}..{int(hi)}")


if __name__ == "__main__":
    main()
