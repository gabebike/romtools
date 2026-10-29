"""Tabla de rebotes y vuelos del balón medidas en un rally real del ROM.

Fuente: lista de objetos del motor  ($05A0 = balón, $05A4 = sombra).
Bote = frame en que y_sombra == y_balón (dy = 0).
"""
import struct
from pathlib import Path

import numpy as np

CARP = Path(r"K:\Documents\Mesen2\LuaScriptData\fisica2")
PASO = 4 + 131072


def cargar():
    b = (CARP / "wram.bin").read_bytes()
    filas = []
    for i in range(len(b) // PASO):
        off = i * PASO
        f = struct.unpack_from("<I", b, off)[0]
        w = np.frombuffer(b, dtype=np.uint8, count=131072, offset=off + 4)
        bx, by, sx, sy = (int(w[0x5A0]), int(w[0x5A1]),
                          int(w[0x5A4]), int(w[0x5A5]))
        filas.append((f, bx, by, sx, sy) if by < 224 else (f, None, None, None, None))
    return filas


def main():
    filas = cargar()
    print("== rebotes y vuelos (lista de objetos) ==")
    print("inicio  fin   dur  y_ini y_fin  dy_max  dx/f   dy_sombra/f")
    vuelos, act = [], []
    for f, bx, by, sx, sy in filas:
        if by is None or (sx == 0 and sy == 224):
            if len(act) >= 4:
                vuelos.append(act)
            act = []
            continue
        act.append((f, bx, by, sx, sy))
    if len(act) >= 4:
        vuelos.append(act)

    for v in vuelos:
        dy = np.array([t[4] - t[2] for t in v], dtype=int)
        # cortar en los mínimos locales (= botes)
        cortes = [0] + [i for i in range(1, len(dy) - 1)
                        if dy[i] == 0 and dy[i - 1] > 0] + [len(dy) - 1]
        for a, b in zip(cortes, cortes[1:]):
            if b - a < 3:
                continue
            tramo = v[a:b + 1]
            d = dy[a:b + 1]
            dxf = (tramo[-1][1] - tramo[0][1]) / (b - a)
            dzf = (tramo[-1][4] - tramo[0][4]) / (b - a)
            print(f"F{tramo[0][0]}  F{tramo[-1][0]}  {b-a:3d}  "
                  f"{tramo[0][4]:5d} {tramo[-1][4]:5d}  {d.max():6d}  "
                  f"{dxf:+6.2f} {dzf:+9.2f}")

    # estadística de la altura proyectada
    dys = np.array([sy - by for f, bx, by, sx, sy in filas
                    if by is not None and not (sx == 0 and sy == 224)], dtype=int)
    print(f"\naltura proyectada dy: min {dys.min()} max {dys.max()} "
          f"mediana {np.median(dys):.0f} px  ({len(dys)} frames)")


if __name__ == "__main__":
    main()
