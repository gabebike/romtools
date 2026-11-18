"""Compara la OAM real con la lista de objetos de $0540-$065F en un frame.

OAM: 544 B = 128 entradas de 4 B (x,y,tile,attr) + 32 B de tabla alta.
La lista de objetos del motor: entradas de 4 B (x,y,tile,attr) en $0540...
"""
import struct
from pathlib import Path

import numpy as np

CARP = Path(r"R:\Documents\Mesen2\LuaScriptData\fisica2")
PASO_W = 4 + 131072
PASO_O = 4 + 544
DESDE = 0x540
HASTA = 0x660


def main(fr_objetivo=2750):
    bw = (CARP / "wram.bin").read_bytes()
    bo = (CARP / "oam.bin").read_bytes()
    wr = oa = None
    for i in range(len(bw) // PASO_W):
        off = i * PASO_W
        if struct.unpack_from("<I", bw, off)[0] == fr_objetivo:
            wr = np.frombuffer(bw, dtype=np.uint8, count=131072, offset=off + 4)
            break
    for i in range(len(bo) // PASO_O):
        off = i * PASO_O
        if struct.unpack_from("<I", bo, off)[0] == fr_objetivo:
            oa = np.frombuffer(bo, dtype=np.uint8, count=544, offset=off + 4)
            break
    if wr is None or oa is None:
        print("frame no encontrado")
        return

    print(f"=== F{fr_objetivo}: OAM (fin de frame) ===")
    for e in range(64):
        x, y, t, a = oa[e * 4], oa[e * 4 + 1], oa[e * 4 + 2], oa[e * 4 + 3]
        if y >= 0xE0:
            continue
        print(f"  OAM[{e:2d}] x={x:3d} y={y:3d} tile={t:3d} attr=0x{a:02X}")

    print(f"\n=== $0540-$065F (lista de objetos) ===")
    for a in range(DESDE, HASTA, 4):
        x, y, t, at = (int(wr[a]), int(wr[a + 1]), int(wr[a + 2]), int(wr[a + 3]))
        if y >= 0xE0 and x == 0:
            continue
        print(f"  ${a:04X} x={x:3d} y={y:3d} b2={t:3d} attr=0x{at:02X}")


if __name__ == "__main__":
    main()
