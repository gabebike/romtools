"""Aisla golpes de raqueta por proximidad jugador-balon y valida T."""
from __future__ import annotations

import struct
import sys
from collections import Counter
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
        bx=d[w + 0x42B], by=d[w + 0x42F], bz=d[w + 0x433],
        id1=u16(d, w + 0x0B8),
        tx0=u16(d, w + 0x0D0), tx1=u16(d, w + 0x1D0),
        p1x=d[w + 0x02B], p1y=d[w + 0x02F], p1z=d[w + 0x033],
        p2x=d[w + 0x12B], p2y=d[w + 0x12F], p2z=d[w + 0x133],
    )


def dump(fr0, fr1):
    print(f"{'fr':>6} {'vx':>6} {'vy':>6} {'vz':>5} {'bx':>4} {'by':>3} {'bz':>3}"
          f" {'p1x':>4} {'p1y':>3} {'p1z':>3} {'p2x':>4} {'p2y':>3} {'p2z':>3}"
          f" {'tx0':>4} {'tx1':>4}")
    for fr in range(fr0, fr1 + 1):
        f = cache.get(fr)
        if not f:
            continue
        print(f"{fr:6d} {f['vx']:6d} {f['vy']:6d} {f['vz']:5d} {f['bx']:4d}"
              f" {f['by']:3d} {f['bz']:3d} {f['p1x']:4d} {f['p1y']:3d}"
              f" {f['p1z']:3d} {f['p2x']:4d} {f['p2y']:3d} {f['p2z']:3d}"
              f" {f['tx0']:4d} {f['tx1']:4d}")


for fr in (3612, 5779, 3181):
    print(f"===== {fr} =====")
    dump(fr - 4, fr + 4)
    print()

print("Golpes con jugador cerca (|dx|<=40, |dy|<=12):")
n = 0
for fr in range(2150, max(cache) - 1):
    a, b = cache.get(fr), cache.get(fr + 1)
    if not a or not b:
        continue
    dvz = b['vz'] - a['vz']
    dh = abs(b['vx'] - a['vx']) + abs(b['vy'] - a['vy'])
    if not (dvz >= 200 and dh >= 100):
        continue
    for quien, px, py, tx in (('p1', b['p1x'], b['p1y'], b['tx0']),
                              ('p2', b['p2x'], b['p2y'], b['tx1'])):
        if abs((b['bx'] - px + 128) % 256 - 128) <= 40 and abs(b['by'] - py) <= 12:
            dxx = ((tx - b['bx'] + 128) % 256) - 128
            print(f"  fr {fr+1:5d} {quien} dx={dxx:4d} Vx={b['vx']:5d}"
                  f" z={b['z']:5d} vz={b['vz']:4d} b=({b['bx']},{b['by']},{b['bz']})"
                  f" p=({px},{py},{b['p1z'] if quien=='p1' else b['p2z']})"
                  f" tx={tx}")
            n += 1
            break
    if n >= 30:
        break
print('total mostrados', n)
