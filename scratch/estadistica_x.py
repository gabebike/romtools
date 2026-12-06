"""Estadistica de $142B/$142C (x pixel) y $10D0/$11D0 altos en toda la traza."""
from __future__ import annotations

import struct
import sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

T2 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs2\traza2.bin")
REC = 1093
d = T2.read_bytes()


def u16(b, o):
    return b[o] | (b[o + 1] << 8)


hi_x = Counter()
hi_t0 = Counter()
hi_t1 = Counter()
max_x = 0
min_x = 999
max_t0 = 0
min_t0 = 999
max_t1 = 0
min_t1 = 999
ejemplos = []
for i in range(len(d) // REC):
    o = i * REC
    w = o + 4
    fr = struct.unpack_from("<I", d, o)[0]
    xb = d[w + 0x42B]
    xc = d[w + 0x42C]
    t0 = u16(d, w + 0x0D0)
    t1 = u16(d, w + 0x1D0)
    hi_x[xc] += 1
    hi_t0[t0 >> 8] += 1
    hi_t1[t1 >> 8] += 1
    if xb > max_x:
        max_x = xb
    if xb < min_x:
        min_x = xb
    if t0 > max_t0:
        max_t0 = t0
    if t0 < min_t0 and t0 > 0:
        min_t0 = t0
    if t1 > max_t1:
        max_t1 = t1
    if t1 < min_t1 and t1 > 0:
        min_t1 = t1
    if xc != 0 and len(ejemplos) < 10:
        ejemplos.append((fr, xb, xc, t0, t1))

print('$142C (byte alto x bola) top:', hi_x.most_common(8))
print('x byte rango:', min_x, max_x)
print('$10D0 rango:', min_t0, max_t0, 'altos:', hi_t0.most_common(8))
print('$11D0 rango:', min_t1, max_t1, 'altos:', hi_t1.most_common(8))
print('ejemplos con $142C!=0:', ejemplos)
