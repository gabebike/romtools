"""Cruza cada golpe real de traza2 con la formula de $81:B35F:
Vx = ((Spd * modY) >> 8) * distMod >> 8, con modY de $B2A7 y distMod de $B277.
Mide tambien el frame exacto de impacto como el mayor cambio de velocidad
dentro de los 15 frames siguientes al cambio de $10B8.
"""
from __future__ import annotations

import statistics
import struct
import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

T2 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs2\traza2.bin")
REC = 1093
O_VX, O_VY, O_VZ = 0x41E, 0x422, 0x426
O_XL = 0x42A
O_YL = 0x42E
O_ZL = 0x432
O_ID1 = 0x0B8
O_PY = 0x02F
O_TX = 0x0D0
O_MOD = 0x0D2
O_PX = 0x02B
O_SIDE = 0x06E

d = T2.read_bytes()
n = len(d) // REC


def s16(b, o):
    v = b[o] | (b[o + 1] << 8)
    return v - 0x10000 if v & 0x8000 else v


def u16(b, o):
    return b[o] | (b[o + 1] << 8)


filas = []
for i in range(n):
    o = i * REC
    fr = struct.unpack_from("<I", d, o)[0]
    w = o + 4
    filas.append(dict(
        fr=fr, vx=s16(d, w + O_VX), vy=s16(d, w + O_VY), vz=s16(d, w + O_VZ),
        x=u16(d, w + O_XL), y=u16(d, w + O_YL), z=u16(d, w + O_ZL),
        id1=u16(d, w + O_ID1), py=u16(d, w + O_PY), tx=s16(d, w + O_TX),
        mod=u16(d, w + O_MOD), px=u16(d, w + O_PX), side=u16(d, w + O_SIDE)))

SPD = [61, 49, 58, 45, 45, 48, 45, 45, 67, 74, 77, 85, 96, 43, 50, 60,
       40, 36, 30, 26, 96, 121, 144, 175]
VZT = [608, 544, 416, 640, 496, 768, 784, 768, 256, 48, 16, 0, -32, 448, 96,
       80, 384, 512, 912, 944, -64, -64, -80, -80]
MODY = [0x40] * 10 + [0x41, 0x42, 0x43, 0x44, 0x44, 0x45, 0x46, 0x47,
                       0x48, 0x48, 0x49, 0x4A, 0x4B, 0x4C, 0x4C, 0x4D, 0x4E,
                       0x4F, 0x50, 0x50, 0x51, 0x52, 0x53, 0x54, 0x54, 0x55,
                       0x56, 0x57, 0x58, 0x58, 0x59, 0x5A, 0x5B, 0x5C, 0x5C,
                       0x5D, 0x5E, 0x5F]
DISTM = [0x2000, 0x1FE0, 0x1FC0, 0x1FA0, 0x1F80, 0x1F60, 0x1F40, 0x1F20,
         0x1F00, 0x1EC0, 0x1E80, 0x1E40, 0x1E00, 0x1D80, 0x1D00, 0x1C80,
         0x1C00, 0x1B40, 0x1A80, 0x19C0, 0x1900, 0x1800, 0x1700, 0x1600]

# detectar cambios de id y buscar impacto en los 15 frames siguientes
eventos = []
for i in range(1, len(filas) - 16):
    a, b = filas[i - 1], filas[i]
    if b['fr'] - a['fr'] != 1 or b['id1'] == a['id1'] or b['id1'] == 0:
        continue
    best = None
    best_score = 0
    for k in range(i, min(i + 16, len(filas))):
        p, q = filas[k - 1], filas[k]
        if q['fr'] - p['fr'] != 1:
            continue
        score = abs(q['vx'] - p['vx']) + abs(q['vz'] - p['vz'])
        # golpe: pelota en el aire; bote: z ~ 0
        if q['z'] > 2 * 256 and q['vz'] > -400 and score > best_score:
            best_score = score
            best = (q, k)
    if best is not None and best_score > 120:
        eventos.append((b['id1'], best[0]))

print(f"eventos: {len(eventos)}")
print(f"{'id':>3} {'ent':>3} {'Spd':>3} {'py':>4} {'tx':>5} {'bx':>5} {'dist':>5}"
      f" {'Vx':>6} {'Vz':>6} {'pred':>6}  alto")
por_ent = defaultdict(list)
for idx, q in eventos[:100]:
    ent = idx // 2
    if ent >= 24:
        continue
    dist = abs(q['tx'] - (q['x'] >> 8))
    di = min(23, (dist & 0x1F0) >> 4)
    my = min(47, max(0, (q['py'] >> 8) - 0xF8)) if q['side'] == 0 else 0
    # formula
    p1 = (SPD[ent] * MODY[my]) >> 8
    pred = (p1 * DISTM[di]) >> 8
    print(f"{idx:3d} {ent:3d} {SPD[ent]:3d} {q['py'] >> 8:4d} {q['tx']:5d}"
          f" {q['x'] >> 8:5d} {dist:5d} {q['vx']:6d} {q['vz']:6d} {pred:6d}"
          f" {q['z'] >> 8:4d}")
    por_ent[ent].append((abs(q['vx']), q['vz'], pred))

print()
print(f"{'ent':>3} {'n':>3} {'|Vx|med':>8} {'predmed':>8} {'ratio':>6} {'Vzmed':>7}")
for ent in sorted(por_ent):
    v = por_ent[ent]
    ax = statistics.median(x[0] for x in v)
    pr = statistics.median(x[2] for x in v)
    vz = statistics.median(x[1] for x in v)
    print(f"{ent:3d} {len(v):3d} {ax:8.1f} {pr:8.1f} {ax / pr if pr else 0:6.3f} {vz:7.1f}")
