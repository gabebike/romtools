"""Deduce $1074/$1078/$107A/$107C/$107E por jugador a partir de los 98 hits."""
from __future__ import annotations

import re
import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

pat = re.compile(
    r"^ENT f=(\d+) A=([0-9A-F]+) Y=([0-9A-F]+) .*? id=(\d+) char=([0-9A-F]+)"
    r" px=(\d+) py=(\d+) pz=(\d+) bx=(\d+) by=(\d+) bz=(\d+)")

filas = []
for ln in Path(r"R:\Documents\Mesen2\LuaScriptData\sonda_tabla_golpes\golpes.log").read_text(
        encoding="utf-8", errors="replace").splitlines():
    m = pat.match(ln)
    if m:
        g = m.groups()
        filas.append(dict(f=int(g[0]), A=int(g[1], 16), Y=int(g[2], 16),
                          X=int(g[3]), char=int(g[4], 16), px=int(g[5]),
                          py=int(g[6]), pz=int(g[7]), bz=int(g[10])))

print(f"{'Y':>5} {'char':>4} {'n':>3}  $1074  $1078 $107A $107C $107E  (deducidos)")
por_y = defaultdict(list)
for h in filas:
    por_y[h["Y"]].append(h)

for Y in sorted(por_y):
    hs = por_y[Y]
    bases = defaultdict(list)
    offs = defaultdict(list)
    for h in hs:
        t = h["X"] // 2
        A = h["A"]
        if t <= 3:
            off = (0x17, 0x1B, 0x1F, 0x23)[t]
            bases[A - off].append(h["f"])
        elif 8 <= t <= 19:
            r4 = (t - 8) % 4
            if r4 in (0, 2):
                bases[0x8631].append(h["f"])
                offs["107A"].append(A - 0x8631)
            elif h["bz"] >= 0x0E:
                bases[0x8645].append(h["f"])
                offs["107A"].append(A - 0x8645)
            else:
                base = 0x8611 if r4 == 1 else 0x8621
                bases[base].append(h["f"])
                offs["1078"].append(A - base)
        elif t in (20, 21) and not (0xCC <= h["py"] < 0x12C):
            bases[A - 0x1B].append(h["f"])
        elif t in (22, 23) and not (0xCC <= h["py"] < 0x12C):
            bases[A - 0x23].append(h["f"])
        elif t == 28:
            bases[0x8661].append(h["f"])
            offs["107C"].append(A - 0x8661)
        elif t == 29:
            bases[0x8671].append(h["f"])
            offs["107C"].append(A - 0x8671)
        elif t == 30:
            bases[0x8681].append(h["f"])
            offs["107E"].append(A - 0x8681)
        elif t == 31:
            bases[0x8691].append(h["f"])
            offs["107E"].append(A - 0x8691)
        elif t == 32:
            bases[A - 0x0F].append(h["f"])
        elif t == 33:
            bases[A - 0x13].append(h["f"])
    base_txt = ", ".join(f"${b:04X}x{len(v)}" for b, v in sorted(bases.items()))
    off_txt = " ".join(f"{k}={sorted(set(v))}" for k, v in sorted(offs.items()))
    chars = sorted(set(h["char"] for h in hs))
    print(f"{Y:03X}   {chars}  {len(hs):3d}  {base_txt:24s} {off_txt}")

print()
print("Detalle de ids 20..23 y 24..33:")
for h in filas:
    t = h["X"] // 2
    if t >= 20:
        print(f"  f={h['f']:5d} Y={h['Y']:03X} t={t:2d} py={h['py']:3d}"
              f" bz={h['bz']:2d} A=${h['A']:04X}")
