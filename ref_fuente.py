"""ref_fuente.py - Busca referencias a las tablas $009225 / $009241 (y $009295)
para ver quien las usa, y desensambla el routine previo completo.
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

targets = {
    0x9225: "tabla1 $009225",
    0x9241: "tabla2 $009241",
    0x9295: "tabla3 $009295",
}

print("=" * 100)
print("REFERENCIAS (operandos de 16 bits) a las tablas de fuente")
print("=" * 100)
for i in range(len(d) - 2):
    w = d[i] | (d[i + 1] << 8)
    if w in targets:
        a = r.offset_to_addr(i)
        bank = a >> 16
        if bank in (0x00, 0x01, 0x02, 0x03, 0x06, 0x07, 0x08, 0x09):
            print(f"  ${a:06X}: operando ${w:04X} = {targets[w]}")
            for x in disasm_range(d, r.to_offset, r.offset_to_addr, i - 10, 0x18):
                o2 = r.to_offset(x.addr)
                mark = '>>' if x.addr == a else '  '
                print(f"  {mark} {x.addr:06X}  {d[o2:o2+x.size].hex(' '):<14}  {x.text}")
            print()

print("=" * 100)
print("ROUTINE COMPLETA $009180 .. $009228")
print("=" * 100)
for x in disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(0x009180), 0xA8):
    o2 = r.to_offset(x.addr)
    print(f"  {x.addr:06X}  {d[o2:o2 + x.size].hex(' '):<16}  {x.text}")
