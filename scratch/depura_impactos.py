"""Depura el detector de impactos y muestra g1/g2/id alrededor de 3612."""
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
        id1=u16(d, w + 0x0B8), tx=u16(d, w + 0x0D0),
        ty=u16(d, w + 0x0D2), g1=d[w + 0x128], g2=d[w + 0x12A],
        b126=d[w + 0x126], b127=d[w + 0x127], b128=d[w + 0x128],
        b129=d[w + 0x129], b12a=d[w + 0x12A], b12b=d[w + 0x12B],
    )

print(f"{'fr':>6} {'vx':>6} {'vy':>6} {'vz':>5} {'z':>6} {'id':>3}"
      f" {'g1':>3} {'g2':>3} {'0126..012B'}")
for fr in range(3605, 3622):
    f = cache.get(fr)
    if not f:
        continue
    print(f"{fr:6d} {f['vx']:6d} {f['vy']:6d} {f['vz']:5d} {f['z']:6d}"
          f" {f['id1']:3d} {f['g1']:3d} {f['g2']:3d}"
          f" {f['b126']:02X} {f['b127']:02X} {f['b128']:02X}"
          f" {f['b129']:02X} {f['b12a']:02X} {f['b12b']:02X}")

print()
n = 0
for fr in range(2150, max(cache) - 1):
    a, b = cache.get(fr), cache.get(fr + 1)
    if not a or not b:
        continue
    dvz = b['vz'] - a['vz']
    dh = abs(b['vx'] - a['vx']) + abs(b['vy'] - a['vy'])
    if dvz >= 250 and dh >= 100 and (b['z'] >> 8) >= 6 and b['vz'] > 0:
        print(f"cand {fr+1}: dvz={dvz} dh={dh} z={b['z']} g1={b['g1']}"
              f" g2={b['g2']} vx={b['vx']} dx={b['tx']-(b['x']>>8)}")
        n += 1
        if n >= 20:
            break
print('candidatos', n)
