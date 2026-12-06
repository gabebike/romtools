"""Agrupa los impactos de traza2 por indice $10B8 y mide Vx/Vz de salida."""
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
    filas.append((fr, s16(d, w + O_VX), s16(d, w + O_VY), s16(d, w + O_VZ),
                  u16(d, w + O_ID1), u16(d, w + O_ID2)))

por_id = defaultdict(list)
for a, b in zip(filas, filas[1:]):
    if b[0] - a[0] != 1:
        continue
    dvx = b[1] - a[1]
    dvz = b[3] - a[3]
    if abs(dvx) >= 40 or abs(dvz) >= 80:
        if b[5] != 0:
            idx = b[5]
        else:
            idx = b[4]
        por_id[idx].append((b[0], b[1], b[2], b[3], abs(b[1]), abs(b[3])))

print(f"{'id':>3} {'n':>4} {'|Vx| med':>9} {'|Vx| min':>8} {'|Vx| max':>8}"
      f" {'Vz med':>8} {'Vz min':>7} {'Vz max':>7}  muestras (|Vx|,Vz)")
for idx in sorted(por_id):
    v = por_id[idx]
    ax = [x[4] for x in v]
    vz = [x[3] for x in v]
    muestra = ', '.join(f"({x[4]},{x[3]})" for x in v[:6])
    print(f"{idx:3d} {len(v):4d} {statistics.median(ax):9.1f} {min(ax):8d}"
          f" {max(ax):8d} {statistics.median(vz):8.1f} {min(vz):7d} {max(vz):7d}  {muestra}")

# tabla ROM para comparar
print()
print("TABLA ROM (idx 0..23, Spd / Vz*16)")
tab = [
    (0, 61, 608, 52, 20), (1, 49, 544, 25, 28), (2, 58, 416, 25, 25),
    (3, 45, 640, 27, 28), (4, 45, 496, 21, 43), (5, 48, 768, 64, 64),
    (6, 45, 784, 45, 40), (7, 45, 768, 56, 56), (8, 67, 256, 22, 32),
    (9, 74, 48, 3, 56), (10, 77, 16, 2, 52), (11, 85, 0, 1, 24),
    (12, 96, -32, 25, 25), (13, 43, 448, 22, 30), (14, 50, 96, 5, 21),
    (15, 60, 80, 5, 52), (16, 40, 384, 14, 14), (17, 36, 512, 14, 31),
    (18, 30, 912, 20, 31), (19, 26, 944, 17, 32), (20, 96, -64, 34, 34),
    (21, 121, -64, 54, 54), (22, 144, -80, 61, 61), (23, 175, -80, 75, 75),
]
for r in tab:
    print(f"{r[0]:3d} Spd={r[1]:3d} Vz={r[2]:4d} G1={r[3]:2d} G2={r[4]:2d}")
