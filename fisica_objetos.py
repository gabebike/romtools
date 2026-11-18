"""Física del balón desde la lista de objetos del motor ($05A0/$05A4).

La entrada del balón es (x, y_balon, tile, attr) y la de su sombra
(x, y_sombra, tile+1, attr).  La diferencia dy = y_sombra - y_balon es la
ALTURA del balón en las unidades de proyección del propio juego, disponible
para TODOS los frames (no hay oclusión ni detección por color).

De un vuelo parabólico:  dy(t) = a + b*t - g*t^2/2  ->  g = 2*a2
Unidades: px/frame^2 (a 60 fps).  dx, dz del suelo salen igual de x e y_sombra.
"""
import struct
from pathlib import Path

import numpy as np

CARP = Path(r"R:\Documents\Mesen2\LuaScriptData\fisica2")
PASO = 4 + 131072


def cargar():
    b = (CARP / "wram.bin").read_bytes()
    filas = []
    for i in range(len(b) // PASO):
        off = i * PASO
        f = struct.unpack_from("<I", b, off)[0]
        w = np.frombuffer(b, dtype=np.uint8, count=131072, offset=off + 4)
        bx, by = int(w[0x5A0]), int(w[0x5A1])
        sx, sy = int(w[0x5A4]), int(w[0x5A5])
        if by >= 224:          # entrada oculta
            filas.append((f, None, None, None, None))
        else:
            filas.append((f, bx, by, sx, sy))
    return filas


def main():
    filas = cargar()
    print("frame  x  y_balon  y_sombra   dy   y_sombra_prev")
    for f, bx, by, sx, sy in filas:
        if 2685 <= f <= 2800:
            print(f"{f:5d} {bx:5d} {by:6d} {sy:8d} {sy-by:5d}")

    # tramos de vuelo: dy>0 sostenido
    tramos, act = [], []
    for f, bx, by, sx, sy in filas:
        if by is None:
            if len(act) >= 12:
                tramos.append(act)
            act = []
            continue
        act.append((f, bx, by, sx, sy, sy - by))
    if len(act) >= 12:
        tramos.append(act)

    print(f"\n{len(tramos)} tramos")
    gs = []
    for tr in tramos:
        f = np.array([t[0] for t in tr], dtype=float)
        h = np.array([t[5] for t in tr], dtype=float)
        # un arco: desde el mínimo de dy hasta el siguiente mínimo
        mins = [i for i in range(1, len(h) - 1) if h[i] <= h[i - 1] and h[i] <= h[i + 1]]
        for a, b in zip(mins, mins[1:]):
            if b - a < 10:
                continue
            tt = np.arange(b - a + 1, dtype=float)
            hh = h[a:b + 1]
            c = np.polyfit(tt, hh, 2)
            if c[0] >= 0:
                continue
            g = -2 * c[0]
            res = np.abs(hh - np.polyval(c, tt)).max()
            gs.append(g)
            dx = (tr[b][1] - tr[a][1]) / (b - a)
            dz = (tr[b][4] - tr[a][4]) / (b - a)
            print(f"  F{tr[a][0]}..F{tr[b][0]} ({b-a:2d}f) h_max {hh.max():5.1f} px "
                  f"g {g:6.2f} px/f^2  resid {res:5.2f}  "
                  f"dx {dx:+6.2f} dz {dz:+6.2f} px/f  rebote en y={tr[a][4]}")
    if gs:
        print(f"\ngravedad mediana {np.median(gs):.2f} px/frame^2 "
              f"({np.median(gs)*3600:.0f} px/s^2)")


if __name__ == "__main__":
    main()
