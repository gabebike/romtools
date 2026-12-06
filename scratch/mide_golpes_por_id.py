"""Golpes reales = cambio de $10B8 del jugador. Mide la velocidad de la
pelota en ese frame y agrupa por indice nuevo."""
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
O_XL, O_XH = 0x42A, 0x42B
O_YL, O_YH = 0x42E, 0x42F
O_ZL, O_ZH = 0x432, 0x433
O_ID1, O_ID2 = 0x0B8, 0x0E8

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
        id1=u16(d, w + O_ID1), id2=u16(d, w + O_ID2)))

# cambios de id por jugador
eventos = []
for a, b in zip(filas, filas[1:]):
    if b['fr'] - a['fr'] != 1:
        continue
    if b['id1'] != a['id1']:
        eventos.append(('P1', a['id1'], b['id1'], b))
    if b['id2'] != a['id2']:
        eventos.append(('P2', a['id2'], b['id2'], b))

print(f"cambios de id: {len(eventos)}")
print(f"{'frame':>7} {'pj':>2} {'viejo':>5} {'nuevo':>5} {'Vx':>7} {'Vy':>7} {'Vz':>6}"
      f" {'alto':>5} {'sueloY':>6} {'sueloX':>6}")
for pj, old, new, b in eventos[:80]:
    print(f"{b['fr']:7d} {pj:>2} {old:5d} {new:5d} {b['vx']:7d} {b['vy']:7d}"
          f" {b['vz']:6d} {b['z'] >> 8:5d} {b['y'] >> 8:6d} {b['x'] >> 8:6d}")

# agrupar por id nuevo, solo eventos con pelota en el aire y |Vx|>10
por_id = defaultdict(list)
for pj, old, new, b in eventos:
    if b['z'] > 256 and b['vz'] > -400:
        por_id[new].append(b)

print()
print(f"{'id':>3} {'n':>4} {'|Vx|med':>8} {'|Vx|min':>8} {'|Vx|max':>8}"
      f" {'Vzmed':>7} {'Vzmin':>6} {'Vzmax':>6}  muestras")
for idx in sorted(por_id):
    v = por_id[idx]
    ax = [abs(x['vx']) for x in v]
    vz = [x['vz'] for x in v]
    muestra = ', '.join(f"({abs(x['vx'])},{x['vz']})" for x in v[:8])
    print(f"{idx:3d} {len(v):4d} {statistics.median(ax):8.1f} {min(ax):8d}"
          f" {max(ax):8d} {statistics.median(vz):7.1f} {min(vz):6d} {max(vz):6d}  {muestra}")
