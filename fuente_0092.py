"""fuente_0092.py - Vuelca $0091C0..$009330 (tablas de fuente en bank 00)
y busca el uso de esa zona (quien la indexa).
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

addr = 0x0091C0
off = r.to_offset(addr)
print("=" * 100)
print("VUELCO $0091C0 .. $009340")
print("=" * 100)
for i in range(0, 0x180, 16):
    b = d[off + i: off + i + 16]
    txt = ''.join(chr(c) if 32 <= c < 127 else '.' for c in b)
    print(f"  ${addr + i:06X}  {b.hex(' '):<47}  {txt}")

print()
print("=" * 100)
print("DESENSAMBLADO $0091E0 .. $009350")
print("=" * 100)
for x in disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(0x0091E0), 0x170):
    o2 = r.to_offset(x.addr)
    print(f"  {x.addr:06X}  {d[o2:o2 + x.size].hex(' '):<16}  {x.text}")
