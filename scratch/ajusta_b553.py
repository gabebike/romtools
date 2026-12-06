"""Busca la variante exacta de $B553 y el estado de llamada que reproducen Vx.

Candidatos:
  Vz_call = Vz_trace + G1 (pre-gravedad) o Vz_trace
  z_call  = z_trace + k*Vz_trace + j*G1 + m*(Vz_trace+G1)
  producto $808B65 anadido: byte alto, byte medio, palabra baja, producto 16b
"""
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
        id1=u16(d, w + 0x0B8), tx=u16(d, w + 0x10D0 - 0x1000),
        ty=u16(d, w + 0x10D2 - 0x1000),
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


def b553(vz, g1, g2, z, add_mode):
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
        return div16x8_round(v, g1)
    t1 = div16x8_round(vz, g1)
    a = (t1 - 1) & 0xFF
    half = (vz >> 1) & 0xFFFF
    prod = a * half
    if add_mode == 'hi':
        add = (prod >> 16) & 0xFFFF
    elif add_mode == 'mid':
        add = (prod >> 8) & 0xFFFF
    elif add_mode == 'low':
        add = prod & 0xFFFF
    else:
        add = (prod >> 8) & 0xFF
    w = (add + z) & 0xFFFF
    n = w * ((g2 << 3) & 0xFFFF)
    n += g2 * g2
    s = sqrt_odd((n >> 8) & 0xFFFF)
    v = (((s << 4) - g2) & 0xFFFF) >> 1
    return (div16x8_round(v, g2) + t1) & 0xFFFF


def deduce_g(fr0):
    ds = []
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
    return (Counter(subs).most_common(1)[0][0] if subs else None,
            Counter(bajs).most_common(1)[0][0] if bajs else None)


def t_candidates(dx, vx):
    dx = abs(dx)
    if dx == 0:
        return []
    return [t for t in range(1, 500) if (((dx << 16) // t) >> 8) == abs(vx)]


# estados de llamada candidatos: (nombre, funcion(Vz,G1,z)->(vz,z))
estados = {
    'z, Vz+G1':      lambda vz, g1, z: (vz + g1, z),
    'z, Vz':         lambda vz, g1, z: (vz, z),
    'z-Vz, Vz+G1':   lambda vz, g1, z: (vz + g1, z - vz),
    'z-Vz-G1, Vz+G1': lambda vz, g1, z: (vz + g1, z - vz - g1),
    'z+Vz, Vz+G1':   lambda vz, g1, z: (vz + g1, z + vz),
    'z+Vz+G1, Vz+G1': lambda vz, g1, z: (vz + g1, z + vz + g1),
    'z, Vz+G1 y z+Vz': lambda vz, g1, z: (vz + g1, z + vz),
}
add_modes = ['hi', 'mid', 'low', 'mid8']

score = {(e, a): [0, 0] for e in estados for a in add_modes}
muestras = []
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
    if not cand or len(cand) > 40:
        continue
    for en, fn in estados.items():
        vz_c, z_c = fn(b['vz'], g1, b['z'])
        for am in add_modes:
            t = b553(vz_c, g1, g2, z_c, am)
            if min(cand) <= t <= max(cand):
                score[(en, am)][0] += 1
            else:
                score[(en, am)][1] += 1
    muestras.append((fr + 1, b, g1, g2, cand))

print(f"impactos usados: {len(muestras)}")
print()
ranking = sorted(score.items(), key=lambda kv: -(kv[1][0] / max(1, sum(kv[1]))))
for (en, am), (ok, bad) in ranking[:15]:
    print(f"{en:>16} {am:>4}: {ok:3d}/{ok + bad:3d} = {100 * ok / max(1, ok + bad):5.1f}%")

print()
print("Detalle de los 12 primeros impactos con la mejor variante:")
best = ranking[0][0]
en, am = best
for fr, b, g1, g2, cand in muestras[:12]:
    vz_c, z_c = estados[en](b['vz'], g1, b['z'])
    t = b553(vz_c, g1, g2, z_c, am)
    print(f"  fr {fr}: dx={abs(b['tx'] - (b['x'] >> 8)):3d} Vx={b['vx']:5d}"
          f" z={b['z']:6d} vz={b['vz']:4d} g={g1}/{g2}"
          f" Tvid={min(cand)}-{max(cand)} Trom={t}"
          f" {'OK' if min(cand) <= t <= max(cand) else ''}")
