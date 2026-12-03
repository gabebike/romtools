"""param_unpack.py - Bytes exactos de las rutinas de familia y el
desempaquetador $01:B35F (como usa la direccion que devuelve la familia).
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
print("1) HEX EXACTO $01:B0A9..$B0DC (rutinas de familia)")
print("=" * 84)
o = off(0x01B0A9)
n = 0x01B0DD - 0x01B0A9
for i in range(0, n, 16):
    a = 0x01B0A9 + i
    print(f"  {a:06X}  {d[o+i:o+i+16].hex(' ')}")

print()
print("=" * 84)
print("2) DESEMPAQUETADOR $01:B35F")
print("=" * 84)
ins = disasm_range(d, r.to_offset, r.offset_to_addr, off(0x01B35F), 0x70)
for x in ins:
    oo = off(x.addr)
    print(f"  {x.addr:06X}  {d[oo:oo+x.size].hex(' '):<14}  {x.text}")
