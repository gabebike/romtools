"""Trayectoria de la pelota (balon amarillo + sombra negra) en 400 frames.

Salida: tabla por frame y resumen de arcos (gravedad en px/frame^2) y rebotes.
"""
from pathlib import Path

import numpy as np
from PIL import Image

CARP = Path(r"K:\Documents\Mesen2\LuaScriptData\fisica2")
AMARILLO = (189, 173, 0)


def blobs(m, minpx, maxpx):
    """etiqueta componentes conexas 4-vecinos simples y devuelve centroides"""
    ys, xs = np.nonzero(m)
    vistos = np.zeros(len(xs), dtype=bool)
    pts = list(zip(ys.tolist(), xs.tolist()))
    idx = {p: i for i, p in enumerate(pts)}
    sal = []
    for i, (y, x) in enumerate(pts):
        if vistos[i]:
            continue
        pila = [(y, x)]
        vistos[i] = True
        comp = []
        while pila:
            cy, cx = pila.pop()
            comp.append((cy, cx))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                p = (cy + dy, cx + dx)
                j = idx.get(p)
                if j is not None and not vistos[j]:
                    vistos[j] = True
                    pila.append(p)
        if minpx <= len(comp) <= maxpx:
            a = np.array(comp)
            sal.append((a[:, 1].mean(), a[:, 0].mean(), len(comp)))
    return sal


def main():
    filas = []
    for f in range(2600, 3000):
        p = CARP / f"f{f:05d}.png"
        if not p.exists():
            continue
        im = np.asarray(Image.open(p).convert("RGB"), dtype=np.int16)
        am = (im[:, :, 0] == AMARILLO[0]) & (im[:, :, 1] == AMARILLO[1]) & (im[:, :, 2] == AMARILLO[2])
        nb = blobs(am, 8, 24)
        if len(nb) != 1:
            filas.append((f, None, None, None, None))
            continue
        bx, by, n = nb[0]
        # sombra: negra, debajo, cerca en x
        neg = (im.sum(axis=2) == 0)
        cands = [b for b in blobs(neg, 3, 40)
                 if abs(b[0] - bx) < 26 and 2 < b[1] - by < 70]
        if not cands:
            filas.append((f, bx, by, None, None))
            continue
        sx, sy, sn = min(cands, key=lambda b: abs(b[1] - by - 25))
        filas.append((f, bx, by, sx, sy))

    print("frame  ball_x ball_y  sombra_x sombra_y  alto_px")
    for f, bx, by, sx, sy in filas:
        if bx is None:
            print(f"{f:5d}  ---")
        elif sx is None:
            print(f"{f:5d} {bx:6.1f} {by:6.1f}   sin sombra")
        else:
            print(f"{f:5d} {bx:6.1f} {by:6.1f} {sx:8.1f} {sy:8.1f} {sy-by:8.1f}")

    # arcos: rachas con sombra
    ok = [(f, bx, by, sx, sy) for f, bx, by, sx, sy in filas if bx is not None and sx is not None]
    print(f"\n{len(ok)} frames con balon+sombra")
    # ajuste de gravedad por tramos de 6 frames: segunda diferencia de (sy-by)
    alt = np.array([sy - by for _, _, _, _, sy in ok])
    fs = np.array([f for f, *_ in ok])
    print("\nsegunda diferencia de la altura (px/frame^2), tramos de 8:")
    for i in range(0, len(alt) - 8, 8):
        tramo = alt[i:i + 9]
        if np.max(np.abs(np.diff(tramo, 2))) > 60:
            continue
        print(f"  F{fs[i]}..F{fs[i+8]} alt={np.round(tramo,1).tolist()} d2={np.round(np.diff(tramo,2),1).tolist()}")


if __name__ == "__main__":
    main()
