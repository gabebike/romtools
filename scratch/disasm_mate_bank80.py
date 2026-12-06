"""Desensambla las rutinas matematicas 80:8B49 / 8B65 / 8B9C / 8D0D y las
tablas de modulacion B277/B2A7 completas."""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snes import SNESRom          # noqa: E402
from disasm import disasm_range   # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data


def disasm(addr, n, titulo):
    print()
    print("=" * 88)
    print(f"{titulo}   (${addr >> 16:02X}:{addr & 0xFFFF:04X})")
    print("=" * 88)
    ins = disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(addr), n)
    for i in ins:
        o = r.to_offset(i.addr)
        print(f"  {i.addr:06X}  {d[o:o+i.size].hex(' '):<12}  {i.text}")


disasm(0x808B49, 40, "MULT 16x16? $80:8B49")
disasm(0x808B65, 40, "MULT 16x8>>8 $80:8B65")
disasm(0x808B9C, 40, "DIVISION $80:8B9C")
disasm(0x808D0D, 40, "DIVISION HW $80:8D0D")

print()
print("=" * 88)
print("TABLA $81:B277 (24 palabras)")
print("=" * 88)
o = r.to_offset(0x81B277)
for i in range(48):
    w = d[o + 2 * i] | (d[o + 2 * i + 1] << 8)
    print(f"  [{i:02d}] 0x{w:04X} = {w}")

print()
print("=" * 88)
print("TABLA $81:B2A7 (24 bytes)")
print("=" * 88)
o = r.to_offset(0x81B2A7)
for i in range(48):
    print(f"  [{i:02d}] 0x{d[o + i]:02X} = {d[o + i]}")
