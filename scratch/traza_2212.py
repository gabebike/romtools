"""Mira $1426/$1422/$141E y la entrada de golpe en la traza para f=2212."""
from __future__ import annotations

import struct
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

T2 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs2\traza2.bin")
REC = 1093
d = T2.read_bytes()


def s16(b, o):
    v = b[o] | (b[o + 1] << 8)
    return v - 0x10000 if v & 0x8000 else v


def u16(b, o):
    return b[o] | (b[o + 1] << 8)


cache = {}
for i in range(len(d) // REC):
    o = i * REC
    fr = struct.unpack_from("<I", d, o)[0]
    w = o + 4
    cache[fr] = dict(
        vx=s16(d, w + 0x41E), vy=s16(d, w + 0x422), vz=s16(d, w + 0x426),
        x=u16(d, w + 0x42A), y=u16(d, w + 0x42E), z=u16(d, w + 0x432),
        id1=u16(d, w + 0x0B8),
        g1=d[w + 0x128], g2=d[w + 0x12A],
    )

for fr in range(2208, 2218):
    f = cache.get(fr)
    if not f:
        continue
    print(f"fr={fr} vx={f['vx']:6d} vy={f['vy']:6d} vz={f['vz']:5d}"
          f" x={f['x']:6d} px={f['x'] >> 8:4d} y={f['y']:6d} z={f['z']:6d}"
          f" id={f['id1']:3d} g1@1128={f['g1']} g2@112A={f['g2']}")
