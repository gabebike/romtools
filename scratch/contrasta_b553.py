"""Contrasta variantes de $B553 con la Vx observada, deduciendo G1/G2 del vuelo."""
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
        id1=u16(d, w + 0x0B8), tx=u16(d, w + 0x0D0),
        ty=u16(d, w + 0x0D2),
    )


def div16x8_round(n, div):
    div &= 0xFF
    if div == 0:
        return 0
    q, r = divmod(n & 0xFFFF, div)
    return (q + (1 if r * 2 >= div else 0)) & 0xFFFF


def sqrt_odd(n):
    if n <= 0:
        return 1
    k = 0
    x = 1
    while x <= n:
        k += 1
        x += 2 * k + 1
    return k + 1


def b553(vz, g1, g2, z, variant):
    vz &= 0xFFFF
    g1 &= 0xFF
    g2 &= 0xFF
    z &= 0xFFFF
    if vz & 0x8000:
        n = (z & 0xFFFF) * ((g1 << 3) & 0xFFFF)
        avz = (-vz) & 0xFFFF
        x = (avz * 2 + g1) & 0xFFFF
        n += x * x
        s = sqrt_odd((n >> 8) & 0xFFFF)
        v = (((s << 4) - x) & 0xFFFF) >> 1
        return (div16x8_round(v, g1) + (-vz >> 1)) & 0xFFFF
    t1 = div16x8_round(vz, g1)
    a = (t1 - 1) & 0xFFFF
    half = (vz >> 1) & 0xFFFF
    if variant == 'low':
        prod = (a & 0xFF) * (half & 0xFF)
    else:
        prod = (a & 0xFF) * half
    if variant in ('low', 'full_hi'):
        add = (prod >> 16) & 0xFFFF
    elif variant == 'full_lo':
        add = prod & 0xFFFF
    else:
        add = (prod >> 8) & 0xFFFF
    w = (add + z) & 0xFFFF
    n = w * ((g2 << 3) & 0xFFFF)
    n += g2 * g2
    s = sqrt_odd((n >> 8) & 0xFFFF)
    v = (((s << 4) - g2) & 0xFFFF) >> 1
    return (div16x8_round(v, g2) + t1) & 0xFFFF


def deduce_g(fr0):
    """Deduce G1 (subida) y G2 (bajada) tras el impacto."""
    ds = []
    g1 = g2 = None
    prev = cache.get(fr0)
    for k in range(1, 80):
        f = cache.get(fr0 + k)
        if not f or not prev:
            break
        dv = prev['vz'] - f['vz']
        if f['vz'] > 0:
            ds.append(('sub', dv))
        elif f['vz'] < 0:
            ds.append(('baj', dv))
        prev = f
    subs = [v for t, v in ds if t == 'sub' and 0 < v < 200]
    bajs = [v for t, v in ds if t == 'baj' and 0 < v < 200]
    if subs:
        g1 = Counter(subs).most_common(1)[0][0]
    if bajs:
        g2 = Counter(bajs).most_common(1)[0][0]
    return g1, g2


def t_candidates(dx, vx):
    """T que producen exactamente esa Vx (division 32 bits)."""
    dx = abs(dx)
    if dx == 0:
        return []
    return [t for t in range(1, 400) if (((dx << 16) // t) >> 8) == abs(vx)]


variants = ['low', 'full_hi', 'full_lo', 'mid16']
score = {v: [0, 0, 0] for v in variants}  # aciertos, fallos, sin datos

print(f"{'fr':>6} {'dx':>4} {'Vx':>5} {'G1':>3} {'G2':>3} {'z':>6}"
      f" {'Vz':>5} {'Tvid':>7} | " + " ".join(f"{v:>8}" for v in variants))
n = 0
for fr in range(2150, max(cache) - 1):
    a, b = cache.get(fr), cache.get(fr + 1)
    if not a or not b:
        continue
    dvz = b['vz'] - a['vz']
    dh = abs(b['vx'] - a['vx']) + abs(b['vy'] - a['vy'])
    if not (dvz >= 200 and dh >= 100 and (b['z'] >> 8) >= 6):
        continue
    g1, g2 = deduce_g(fr + 1)
    if not g1 or not g2:
        continue
    dx = b['tx'] - (b['x'] >> 8)
    cand = t_candidates(dx, b['vx'])
    if not cand:
        continue
    if len(cand) > 30:
        continue
    z = b['z']
    vals = {}
    for v in variants:
        t = b553(b['vz'], g1, g2, z, v)
        vals[v] = t
        if min(cand) <= t <= max(cand):
            score[v][0] += 1
        else:
            score[v][1] += 1
    print(f"{fr + 1:6d} {abs(dx):4d} {b['vx']:5d} {g1:3d} {g2:3d} {z:6d}"
          f" {b['vz']:5d} {min(cand):3d}-{max(cand):<3d} | "
          + " ".join(f"{vals[v]:5d}{'OK ' if min(cand) <= vals[v] <= max(cand) else '   '}"
                     for v in variants))
    n += 1
    if n >= 45:
        break

print()
for v in variants:
    ok, bad, _ = score[v]
    print(f"{v:>8}: {ok}/{ok + bad} aciertos")
