"""Impactos limpios: $1426 sube > 250 con la pelota ya en el aire (z previo
>= 6 px).  Toma el frame del impulso y lo cruza con $10D2, $10D0, $102F."""
from __future__ import annotations

import statistics
import struct
import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

T2 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs2\traza2.bin")
REC = 1093
d = T2.read_bytes()
n = len(d) // REC

B277 = [0x2000, 0x1FE0, 0x1FC0, 0x1FA0, 0x1F80, 0x1F60, 0x1F40, 0x1F20,
        0x1F00, 0x1EC0, 0x1E80, 0x1E40, 0x1E00, 0x1D80, 0x1D00, 0x1C80,
        0x1C00, 0x1B40, 0x1A80, 0x19C0, 0x1900, 0x1800, 0x1700, 0x1600]
IDX277 = {v: i for i, v in enumerate(B277)}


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

    def s(off):
        return s16(d, w + off)

    def u(off):
        return u16(d, w + off)

    filas.append(dict(
        fr=fr, vx=s(0x41E), vy=s(0x422), vz=s(0x426),
        x=u(0x42A), y=u(0x42E), z=u(0x432),
        id1=u(0x0B8), id2=u(0x0E8),
        py1=u(0x02F), py2=u(0x05F),
        dir1=u(0x06E), dir2=u(0x09E),
        tx1=u(0x0D0), tx2=u(0x100),
        m1=u(0x0D2), m2=u(0x102),
        fl1=u(0x094), fl2=u(0x0C4),
        p74=u(0x074), p78=u(0x078),
    ))

imp = []
for i in range(1, len(filas)):
    a, b = filas[i - 1], filas[i]
    if b['fr'] - a['fr'] != 1:
        continue
    if b['vz'] - a['vz'] < 250:
        continue
    if (a['z'] >> 8) < 6:
        continue
    if abs(b['vx']) + abs(b['vy']) < 100:
        continue
    pj = 1 if abs(b['py1'] - (b['y'] >> 8)) <= abs(b['py2'] - (b['y'] >> 8)) else 2
    pid = b['id1'] if pj == 1 else b['id2']
    py = b['py1'] if pj == 1 else b['py2']
    tx = b['tx1'] if pj == 1 else b['tx2']
    mo = b['m1'] if pj == 1 else b['m2']
    dd = b['dir1'] if pj == 1 else b['dir2']
    fl = b['fl1'] if pj == 1 else b['fl2']
    imp.append((b, i, pj, pid, py, tx, mo, dd, fl))

print(f"impactos limpios: {len(imp)}")
print(f"{'frame':>7} {'pj':>2} {'id':>3} {'Vz':>5} {'Vx':>6} {'Vy':>6}"
      f" {'alto':>4} {'py':>4} {'bx':>4} {'tx':>4} {'dif':>4} {'i277':>4}"
      f" {'dir':>3} {'fl':>5} {'p74':>5}")

for b, i, pj, pid, py, tx, mo, dd, fl in imp[:120]:
    dif = tx - (b['x'] >> 8)
    print(f"{b['fr']:7d} {pj:2d} {pid:3d} {b['vz']:5d} {b['vx']:6d}"
          f" {b['vy']:6d} {b['z'] >> 8:4d} {py:4d} {b['x'] >> 8:4d} {tx:4d}"
          f" {dif:4d} {IDX277.get(mo, -1):4d} {dd:3d} {fl:5d}")

print()
print("IMPLIED INDEX vs FACTOR $10D2")
por_idx = defaultdict(list)
for b, i, pj, pid, py, tx, mo, dd, fl in imp:
    idx = IDX277.get(mo)
    if idx is not None:
        por_idx[idx].append((b, pj, pid, py, tx, dd, fl))
for idx in sorted(por_idx):
    v = por_idx[idx]
    print(f"  i277={idx:2d}  n={len(v):3d}  Vz med={statistics.median(x[0]['vz'] for x in v):6.0f}")

print()
print("DISTRIBUCION DE Vz EN EL IMPACTO (posibles entradas de la tabla)")
c = defaultdict(int)
for b, i, pj, pid, py, tx, mo, dd, fl in imp:
    v = b['vz']
    c[v] += 1
for v, k in sorted(c.items(), key=lambda x: -x[1])[:30]:
    print(f"  Vz={v:5d}  n={k:4d}")

print()
print("VELOCIDAD TOTAL EN PLANO EN EL IMPACTO (1/256 px/f)")
tot = [((b['vx'] ** 2 + b['vy'] ** 2) ** 0.5) for b, *_ in imp]
print(f"  n={len(tot)} mediana={statistics.median(tot):.1f}  "
      f"p10={sorted(tot)[len(tot) // 10]:.1f}  p90={sorted(tot)[9 * len(tot) // 10]:.1f}")
print(f"  en px/f: mediana={statistics.median(tot) / 256:.2f}")
print(f"  a 22.72 px/m y 60 fps: {statistics.median(tot) / 256 * 60 / 22.72:.1f} m/s")
