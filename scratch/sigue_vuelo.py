"""Sigue un vuelo completo para ver cuando cambia la gravedad y el tiempo hasta el bote."""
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
        x=u16(d, w + 0x42A), y=u16(d, w + 0x42E), z=u16(d, w + 0x432),
        id1=u16(d, w + 0x0B8),
    )


def vuelo(fr0, n, etiqueta):
    print(f"=== {etiqueta}: desde frame {fr0} ===")
    print(f"{'fr':>6} {'vx':>6} {'vy':>6} {'vz':>5} {'dvz':>5} {'z':>5}"
          f" {'y':>4} {'id1':>3}")
    prev = None
    for fr in range(fr0, fr0 + n):
        f = cache.get(fr)
        if not f:
            continue
        dv = '' if prev is None else f"{f['vz'] - prev:5d}"
        print(f"{fr:6d} {f['vx']:6d} {f['vy']:6d} {f['vz']:5d} {dv:>5}"
              f" {f['z'] >> 8:5d} {f['y'] >> 8:4d} {f['id1']:3d}")
        prev = f['vz']
    print()


vuelo(3612, 55, "golpe 31 28 20 13 (Vz 640, G1 32, G2 19)")
vuelo(2685, 55, "golpe 5F FC 29 29 (Vz -64, G 41)")
vuelo(3988, 55, "otro 608")
vuelo(2715, 60, "Vz 528 G1 30?")
