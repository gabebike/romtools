"""Compara target $10D0 vs $11D0 para cada impacto."""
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
        x=u16(d, w + 0x42A), z=u16(d, w + 0x432),
        id1=u16(d, w + 0x0B8),
        tx0=u16(d, w + 0x0D0), tx1=u16(d, w + 0x1D0),
        d6=u16(d, w + 0x0D6), d8=u16(d, w + 0x0D8),
        p1=u16(d, w + 0x02F), p2=u16(d, w + 0x12F),
    )


def t_impl(dx, vx):
    dx = abs(dx)
    if dx == 0 or vx == 0:
        return None
    return dx * 256 / abs(vx)


print(f"{'fr':>6} {'Vx':>5} {'bx':>4} {'tx0':>4} {'dx0':>5} {'T0':>6}"
      f" {'tx1':>4} {'dx1':>5} {'T1':>6} {'id':>3}")
n = 0
for fr in range(2150, max(cache) - 1):
    a, b = cache.get(fr), cache.get(fr + 1)
    if not a or not b:
        continue
    dvz = b['vz'] - a['vz']
    dh = abs(b['vx'] - a['vx']) + abs(b['vy'] - a['vy'])
    if not (dvz >= 200 and dh >= 100 and (b['z'] >> 8) >= 6):
        continue
    bx = b['x'] >> 8
    d0 = b['tx0'] - bx
    d1 = b['tx1'] - bx
    t0 = t_impl(d0, b['vx'])
    t1 = t_impl(d1, b['vx'])
    print(f"{fr + 1:6d} {b['vx']:5d} {bx:4d} {b['tx0']:4d} {d0:5d}"
          f" {t0 if t0 else 0:6.1f} {b['tx1']:4d} {d1:5d}"
          f" {t1 if t1 else 0:6.1f} {b['id1']:3d}")
    n += 1
    if n >= 35:
        break
