"""nombres_v.py - Quién es quién:
 1) P+$00..$07 por V (¿son los nombres en tiles?)
 2) tabla $02:BBD0 (menu -> slot V) y $0110 en runtime
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom          # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data


def reg(v):
    o = r.to_offset(0x018000 + 2 * v)
    return d[o] | (d[o + 1] << 8)


def fo(addr):
    return 0x8000 + (addr & 0x7FFF)


print("=" * 96)
print("1) P+$00..$07 por V (crudo / -0x20 / -0x66)")
print("=" * 96)
for v in range(26):
    P = reg(v)
    b = [d[fo(P + k)] for k in range(8)]
    crudo = "".join(chr(x) if 32 <= x < 127 else "." for x in b)
    m20 = "".join(chr(x - 0x20) if 0x20 <= x - 0x20 < 127 else "." for x in b)
    print(f"  V{v:<3} ${P:04X}  {b}  raw='{crudo}' -20='{m20}'")

print()
print("=" * 96)
print("2) $02:BBD0 - 32 palabras (menu -> slot)")
print("=" * 96)
o = r.to_offset(0x02BBD0)
for k in range(32):
    w = d[o + 2 * k] | (d[o + 2 * k + 1] << 8)
    print(f"  [{k:2d}] {w:04X}" + ("   <- hueco" if w == 0xFFFF else ""))

print()
print("=" * 96)
print("3) $0110 (char -> V) tal y como lo escribe el menu: $02BC5E / $02EF73")
print("=" * 96)
from disasm import disasm_range   # noqa: E402
for addr, nom in ((0x02BC5E, "$02BC5E"), (0x02EF73, "$02EF73")):
    print(f"\n  --- {nom} ---")
    ins = disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(addr), 0x30)
    for x in ins:
        oo = r.to_offset(x.addr)
        print(f"    {x.addr:06X}  {d[oo:oo+x.size].hex(' '):<14}  {x.text}")
