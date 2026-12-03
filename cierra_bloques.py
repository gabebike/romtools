"""cierra_bloques.py - Ultimos dos huecos:
 1) tabla $B061 con 34 entradas (indices 0..33 -> $40/$42 = P+$0F/$P+$13)
 2) ADC #$0027..$2A en bank 01 (lectores indirectos de P+$27..$2A)
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom          # noqa: E402
from disasm import disasm_range   # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data


def off(a):
    return r.to_offset(a)


print("=" * 84)
print("1) TABLA $01:B061 - 34 ENTRADAS")
print("=" * 84)
o = off(0x01B061)
for k in range(34):
    v = d[o + 2 * k] | (d[o + 2 * k + 1] << 8)
    print(f"  [{k:2d}] idx ${k*2:02X} = ${v:04X}")

print()
print("=" * 84)
print("2) ADC #$0027..$2A EN BANCO 01")
print("=" * 84)
for k in (0x27, 0x28, 0x29, 0x2A, 0x0F, 0x13, 0x17, 0x1B, 0x1F, 0x23):
    pat = bytes([0x69, k, 0x00])
    hits = []
    i = 0
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        if 0x8000 <= i < 0x10000:
            hits.append(i)
        i += 1
    print(f"  ADC #${k:02X}: {len(hits)} en bank 01")
    for h in hits[:8]:
        a = r.offset_to_addr(h)
        ins = disasm_range(d, r.to_offset, r.offset_to_addr, h - 7, 8)
        print(f"    --- ${a:06X} ---")
        for x in ins:
            o2 = off(x.addr)
            mark = '>>' if x.addr == a else '  '
            print(f"    {mark} {x.addr:06X}  {d[o2:o2+x.size].hex(' '):<14}  {x.text}")
