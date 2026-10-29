"""OAM cruda: x,y,tile,attr + tabla alta (bit 8 de x y bit de tamano)."""
import struct
from pathlib import Path

import numpy as np

CARP = Path(r"K:\Documents\Mesen2\LuaScriptData\fisica")
datos = (CARP / "oam.bin").read_bytes()
paso = 4 + 544
n = len(datos) // paso
frames = np.zeros(n, dtype=np.int64)
oam = np.zeros((n, 544), dtype=np.uint8)
for i in range(n):
    off = i * paso
    frames[i] = struct.unpack_from("<I", datos, off)[0]
    oam[i] = np.frombuffer(datos, dtype=np.uint8, count=544, offset=off + 4)


def sprites(i):
    """devuelve (slot, x, y, tile, attr, grande, pal, prio, flipx, flipy)"""
    o = oam[i]
    alta = o[512:544]
    sal = []
    for s in range(128):
        g, k = s // 4, s % 4
        x = int(o[s * 4]) | ((int(alta[g]) >> k) & 1) << 8
        y = int(o[s * 4 + 1])
        t = int(o[s * 4 + 2])
        a = int(o[s * 4 + 3])
        grande = bool((int(alta[g]) >> (4 + k)) & 1)
        if y < 224 and x < 256:
            sal.append((s, x, y, t, a, grande, (a >> 1) & 7, a & 1,
                        bool(a & 0x40), bool(a & 0x80)))
    return sal


for idx in (0, 60, 120, 200, 400, 800):
    print(f"\n=== frame {frames[idx]} (idx {idx}) ===")
    for sp in sprites(idx):
        print("  " + str(sp))
