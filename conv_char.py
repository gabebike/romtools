"""conv_char.py - Desensambla $008B15 (JSL $808B15, llamado con A=byte de
caracter) y $008BFF (copiador), por si son la conversion caracter->tile.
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

for addr, tam in ((0x008B15, 0x60), (0x008BFF, 0x40)):
    print("=" * 96)
    print(f"${addr:06X}")
    print("=" * 96)
    for x in disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(addr), tam):
        o2 = r.to_offset(x.addr)
        print(f"  {x.addr:06X}  {d[o2:o2 + x.size].hex(' '):<14}  {x.text}")
    print()

# tambien: que hay en $028C00..$028C20 (la otra rutina con contador)
print("=" * 96)
print("$028BE0 .. $028C20 (la otra rutina de dibujo)")
print("=" * 96)
for x in disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(0x028BE0), 0x44):
    o2 = r.to_offset(x.addr)
    print(f"  {x.addr:06X}  {d[o2:o2 + x.size].hex(' '):<14}  {x.text}")
