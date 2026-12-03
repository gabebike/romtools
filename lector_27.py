"""lector_27.py - Desensambla bien alrededor de $01AE80..$01AF30 (lector de P+$27
=> tabla $AEC5) y vuelca la tabla $AEC5 (256 bytes de punteros?).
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

print("=" * 84)
print("CONTEXTO LECTOR P+$27 - $01AE70..$01AF20 (alineado en $01AE70)")
print("=" * 84)
ins = disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(0x01AE70), 0xB0)
for x in ins:
    o = r.to_offset(x.addr)
    print(f"  {x.addr:06X}  {d[o:o+x.size].hex(' '):<14}  {x.text}")

print()
print("=" * 84)
print("TABLA $AEC5 - 16 entradas de 2 bytes (leidas con X = P+$27 * 2)")
print("=" * 84)
o = r.to_offset(0x01AEC5)
for i in range(0, 32, 2):
    lo, hi = d[o+i], d[o+i+1]
    val = lo | (hi << 8)
    print(f"  idx {i//2:02X}: {lo:02X} {hi:02X} -> ${val:04X}")
