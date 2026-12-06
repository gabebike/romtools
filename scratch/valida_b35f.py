"""Valida la formula de lanzamiento $81:B35F contra impactos reales de traza2.

Un impacto = frame en que $1426 sube > 300 y la pelota esta en el aire
($1433 >= 8).  Para cada uno lee los campos del jugador que golpea y compara
$1422/$141E medidos con la formula de la ROM.
"""
from __future__ import annotations

import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

T2 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs2\traza2.bin")
REC = 1093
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

    def s(off):
        return s16(d, w + off)

    def u(off):
        return u16(d, w + off)

    filas.append(dict(
        fr=fr,
        vx=s(0x41E), vy=s(0x422), vz=s(0x426),
        x=u(0x42A), y=u(0x42E), z=u(0x432),
        id1=u(0x0B8), id2=u(0x0E8),
        py1=u(0x02F), py2=u(0x05F),
        dir1=u(0x06E), dir2=u(0x09E),
        tx1=u(0x0D0), tx2=u(0x100),
        m1=u(0x0D2), m2=u(0x102),
        fl1=u(0x094), fl2=u(0x0C4),
        p74=u(0x074), p78=u(0x078), p7c=u(0x07C),
        p7e=u(0x07E), p80=u(0x080),
    ))

# tabla ROM $8601..$86AF -> indice de fichero
ROM = Path(r"R:\win\Smash Tennis (Europe).sfc").read_bytes()
TAB = ROM[0x0085E0:0x0086C0]

SPD = [61, 49, 58, 45, 45, 48, 45, 45, 67, 74, 77, 85, 96, 43, 50, 60,
       40, 36, 30, 26, 96, 121, 144, 175]
VZT = [608, 544, 416, 640, 496, 768, 784, 768, 256, 48, 16, 0, -32, 448, 96,
       80, 384, 512, 912, 944, -64, -64, -80, -80]

B277 = [0x2000, 0x1FE0, 0x1FC0, 0x1FA0, 0x1F80, 0x1F60, 0x1F40, 0x1F20,
        0x1F00, 0x1EC0, 0x1E80, 0x1E40, 0x1E00, 0x1D80, 0x1D00, 0x1C80,
        0x1C00, 0x1B40, 0x1A80, 0x19C0, 0x1900, 0x1800, 0x1700, 0x1600]
B2A7 = [0x40] * 10 + [0x41, 0x42, 0x43, 0x44, 0x44, 0x45, 0x46, 0x47,
                      0x48, 0x48, 0x49, 0x4A, 0x4B, 0x4C, 0x4C, 0x4D,
                      0x4E, 0x4F, 0x50, 0x50, 0x51, 0x52, 0x53, 0x54,
                      0x54, 0x55, 0x56, 0x57, 0x58, 0x58, 0x59, 0x5A,
                      0x5B, 0x5C, 0x5C, 0x5D, 0x5E, 0x5F]


def pred_1422(ent, py, side_fwd, ball_x, tx, flags):
    """Formula $81:B35F. ent=indice 0..23 de la tabla de 4 bytes."""
    spd = SPD[ent]
    if side_fwd:
        ajuste = (py - 0xF8) & 0xFF
    else:
        ajuste = (0x100 - py) & 0xFF if py >= 0xE0 else (0x108 - py) & 0xFF
    mody = B2A7[ajuste] if 0 <= ajuste < len(B2A7) else 0
    p35 = ((spd & 0xFF) * mody) >> 8
    dist = abs(tx - ball_x) & 0x1F0
    di = dist >> 3
    mult = B277[di] if di < len(B277) else 0
    p35 = ((p35 & 0xFF) * mult) >> 8
    p32 = p35 >> 2
    p30 = p35 >> 3
    if ent < 0x40 and (flags & 0x0C00) not in (0, 0x0C00):
        arriba = (flags & 0x0400) != 0
        abajo = (flags & 0x0800) != 0
        if side_fwd:
            sube = arriba
        else:
            sube = abajo
        if sube:
            if ent >= 0x28 or ent >= 0x10:
                res = p35 - p32
            else:
                res = p35 - p32
        else:
            if 0x10 <= ent < 0x28:
                res = p35 + p32
            else:
                res = p35 + p30
    else:
        res = p35
    return res, ajuste, mody, di, mult


impactos = []
for i in range(1, len(filas) - 1):
    a, b = filas[i - 1], filas[i]
    if b['fr'] - a['fr'] != 1:
        continue
    dvz = b['vz'] - a['vz']
    if dvz > 300 and (b['z'] >> 8) >= 8:
        impactos.append((a, b, dvz))

print(f"impactos detectados: {len(impactos)}")
print()
print(f"{'frame':>7} {'id':>3} {'dvz':>5} {'Vz':>5} {'Vx':>6} {'Vy':>6}"
      f" {'py':>4} {'bx':>4} {'tx':>4} {'dir':>3} {'fl':>5} {'10D2':>5}"
      f" {'pred':>5} {'aj':>3} {'mody':>4} {'di':>2} {'mult':>5} {'ratio':>6}")

por_id = defaultdict(list)
for a, b, dvz in impactos:
    # el jugador que golpea: el que tiene id != 0 y direccion coherente.
    # probamos ambos y nos quedamos con el que tenga |Vx|>40 o id!=0
    cands = []
    for pj, o in ((1, 0), (2, 0x30)):
        pid = b['id1'] if pj == 1 else b['id2']
        if pid == 0:
            continue
        py = b['py1'] if pj == 1 else b['py2']
        tx = b['tx1'] if pj == 1 else b['tx2']
        dd = b['dir1'] if pj == 1 else b['dir2']
        fl = b['fl1'] if pj == 1 else b['fl2']
        # heuristica: devuelve el golpe hacia el lado del jugador
        cands.append((pj, pid, py, tx, dd, fl))
    if not cands:
        continue
    # el que este mas cerca de la pelota en planta
    def dist2(c):
        _, _, py, _, _, _ = c
        return abs(py - (b['y'] >> 8))
    pj, pid, py, tx, dd, fl = min(cands, key=dist2)
    ent = min(23, pid // 2)
    side_fwd = (dd & 1) == 0
    bx = b['x'] >> 8
    pred, aj, mody, di, mult = pred_1422(ent, py, side_fwd, bx, tx, fl)
    vy = b['vy']
    ratio = abs(vy) / pred if pred else 0
    if abs(vy) > 40:
        print(f"{b['fr']:7d} {pid:3d} {dvz:5d} {b['vz']:5d} {b['vx']:6d}"
              f" {vy:6d} {py:4d} {bx:4d} {tx:4d} {dd:3d} {fl:5d} {b['m1'] if pj == 1 else b['m2']:5d}"
              f" {pred:5d} {aj:3d} {mody:4d} {di:2d} {mult:5d} {ratio:6.2f}")
        por_id[pid].append((abs(vy), pred, b['vz']))

print()
print(f"{'id':>3} {'n':>3} {'|Vy|med':>8} {'predmed':>8} {'ratio':>6}"
      f" {'Vzmed':>6} {'d2am':>5} {'d5am':>5}")
for pid in sorted(por_id):
    v = por_id[pid]
    import statistics
    ay = statistics.median(x[0] for x in v)
    pr = statistics.median(x[1] for x in v)
    vz = statistics.median(x[2] for x in v)
    d2 = sum(1 for x in v if abs(x[0] - x[1]) <= 2)
    d5 = sum(1 for x in v if abs(x[0] - x[1]) <= 5)
    print(f"{pid:3d} {len(v):3d} {ay:8.1f} {pr:8.1f} {ay / pr if pr else 0:6.2f}"
          f" {vz:6.1f} {d2:5d} {d5:5d}")
