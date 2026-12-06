"""Muestra el estado completo alrededor de impactos dudosos."""
from __future__ import annotations

import struct
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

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
        id1=u16(d, w + 0x0B8), tx=u16(d, w + 0x0D0), ty=u16(d, w + 0x0D2),
        p1x=u16(d, w + 0x02A), p1y=u16(d, w + 0x02F),
        p2x=u16(d, w + 0x12A), p2y=u16(d, w + 0x12F),
        t1=u16(d, w + 0x1D0), t2=u16(d, w + 0x1D2),
    )


def dump(fr0, fr1):
    print(f"{'fr':>6} {'vx':>6} {'vy':>6} {'vz':>5} {'x':>6} {'y':>6} {'z':>6}"
          f" {'id':>3} {'tx':>4} {'p1x':>5} {'p1y':>5} {'p2x':>5} {'p2y':>5}")
    for fr in range(fr0, fr1 + 1):
        f = cache.get(fr)
        if not f:
            continue
        print(f"{fr:6d} {f['vx']:6d} {f['vy']:6d} {f['vz']:5d} {f['x']:6d}"
              f" {f['y']:6d} {f['z']:6d} {f['id1']:3d} {f['tx']:4d}"
              f" {f['p1x']:5d} {f['p1y']:5d} {f['p2x']:5d} {f['p2y']:5d}")


for fr in (2946, 5779, 3181, 4019):
    print(f"===== {fr} =====")
    dump(fr - 8, fr + 8)
    print()
