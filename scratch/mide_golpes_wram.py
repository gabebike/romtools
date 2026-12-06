"""Mide los golpes reales en traza2.bin: velocidad de salida $1422/$1426,
desplazamiento por frame (para saber las unidades) e indice $10B8 de cada
jugador.  Solo mide; no supone.
"""
from __future__ import annotations

import struct
import sys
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
print(f"registros: {n}  (rec={REC}, resto={len(d) % REC})")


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
        fr=fr,
        vx=s16(d, w + O_VX), vy=s16(d, w + O_VY), vz=s16(d, w + O_VZ),
        x=u16(d, w + O_XL), y=u16(d, w + O_YL), z=u16(d, w + O_ZL),
        id1=u16(d, w + O_ID1), id2=u16(d, w + O_ID2),
    ))

# impactos: cambio brusco de velocidad entre frames consecutivos
print()
print("IMPACTOS (|dVx|>=40 o |dVz|>=80), primeros 60")
print(f"{'frame':>7} {'id1':>5} {'id2':>5} {'Vx':>7} {'Vy':>7} {'Vz':>7}"
      f" {'dx':>7} {'dz':>7} {'x':>7} {'y':>7} {'z':>5}")
impactos = 0
for a, b in zip(filas, filas[1:]):
    if b['fr'] - a['fr'] != 1:
        continue
    dvx = b['vx'] - a['vx']
    dvz = b['vz'] - a['vz']
    if abs(dvx) >= 40 or abs(dvz) >= 80:
        dx = b['x'] - a['x']
        dz = b['z'] - a['z']
        print(f"{b['fr']:7d} {b['id1']:5d} {b['id2']:5d} {b['vx']:7d} {b['vy']:7d}"
              f" {b['vz']:7d} {dx:7d} {dz:7d} {b['x']:7d} {b['y']:7d} {b['z']:5d}")
        impactos += 1
        if impactos >= 60:
            break

# correlacion Vx con dx del mismo frame (unidades)
print()
print("CORRELACION Vx -> dx en frames de vuelo (sin impacto)")
pares = []
for a, b in zip(filas, filas[1:]):
    if b['fr'] - a['fr'] != 1:
        continue
    if abs(b['vx']) > 20:
        pares.append((b['vx'], b['x'] - a['x']))
print(f"  muestras: {len(pares)}")
for vx, dx in pares[:30]:
    print(f"    Vx={vx:7d}  dx={dx:7d}  dx/Vx={dx / vx if vx else 0:.5f}")

# ids mas frecuentes en impactos
from collections import Counter
c1 = Counter()
for a, b in zip(filas, filas[1:]):
    if b['fr'] - a['fr'] != 1:
        continue
    if abs(b['vx'] - a['vx']) >= 40 or abs(b['vz'] - a['vz']) >= 80:
        c1[(b['id1'], b['id2'])] += 1
print()
print("IDs en impactos:", c1.most_common(20))
