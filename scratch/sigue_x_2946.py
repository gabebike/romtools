"""Sigue x/z de la bola tras un golpe para ver si T es tiempo hasta target x."""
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
        id1=u16(d, w + 0x0B8),
    )


def dump(fr0, fr1, paso):
    print(f"{'fr':>6} {'vx':>6} {'vy':>6} {'vz':>5} {'x':>6} {'px':>4}"
          f" {'y':>6} {'z':>6} {'id':>3}")
    for fr in range(fr0, fr1 + 1, paso):
        f = cache.get(fr)
        if not f:
            continue
        print(f"{fr:6d} {f['vx']:6d} {f['vy']:6d} {f['vz']:5d} {f['x']:6d}"
              f" {f['x'] >> 8:4d} {f['y']:6d} {f['z']:6d} {f['id1']:3d}")


dump(2946, 3400, 10)
