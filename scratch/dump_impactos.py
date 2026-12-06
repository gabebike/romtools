"""Dump de $141E/$1422/$1426/$10B8 alrededor de impactos candidatos."""
from __future__ import annotations

import struct
import sys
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


fila = {}
for i in range(n):
    o = i * REC
    fr = struct.unpack_from("<I", d, o)[0]
    w = o + 4
    fila[fr] = dict(
        vx=s16(d, w + 0x41E), vy=s16(d, w + 0x422), vz=s16(d, w + 0x426),
        x=u16(d, w + 0x42A), y=u16(d, w + 0x42E), z=u16(d, w + 0x432),
        id1=u16(d, w + 0x0B8), id2=u16(d, w + 0x0E8),
        py1=u16(d, w + 0x02F), py2=u16(d, w + 0x05F),
    )


def dump(fr0, fr1):
    print(f"--- frames {fr0}..{fr1} ---")
    print(f"{'fr':>6} {'vx':>6} {'vy':>6} {'vz':>5} {'z':>5} {'y':>4}"
          f" {'id1':>3} {'id2':>3} {'py1':>4} {'py2':>4}")
    for fr in range(fr0, fr1 + 1):
        f = fila.get(fr)
        if not f:
            continue
        print(f"{fr:6d} {f['vx']:6d} {f['vy']:6d} {f['vz']:5d} {f['z'] >> 8:5d}"
              f" {f['y'] >> 8:4d} {f['id1']:3d} {f['id2']:3d}"
              f" {f['py1']:4d} {f['py2']:4d}")


for fr in (2685, 2715, 3128, 3612, 3988, 4019, 4074):
    dump(fr - 4, fr + 10)
    print()

# impactos estrictos: subida de vz + cambio horizontal
print("=" * 70)
print("IMPACTOS ESTRICTOS (dvz>=250, |dvx|+|dvy|>=100, z previo>=6)")
print("=" * 70)
for fr in range(2150, max(fila) - 1):
    a, b = fila.get(fr), fila.get(fr + 1)
    if not a or not b:
        continue
    dvz = b['vz'] - a['vz']
    dh = abs(b['vx'] - a['vx']) + abs(b['vy'] - a['vy'])
    if dvz >= 250 and dh >= 100 and (a['z'] >> 8) >= 6:
        print(f"  fr={fr + 1:6d} dvz={dvz:5d} dh={dh:6d}"
              f" v=({b['vx']:6d},{b['vy']:6d},{b['vz']:5d})"
              f" id1={b['id1']:3d} id2={b['id2']:3d}")
