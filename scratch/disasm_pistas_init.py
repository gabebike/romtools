"""Desensambla las rutinas de inicializacion de pista ($01:44xx..$01:49xx)
para ver TODO lo que escriben, no solo $0166/$0168.
"""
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
    print("=" * 84)
    print(titulo)
    print("=" * 84)
    ins = disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(addr), n)
    for i in ins:
        o = r.to_offset(i.addr)
        print(f"  {i.addr:06X}  {d[o:o+i.size].hex(' '):<12}  {i.text}")


for a, n, t in [
    (0x014430, 90, "PISTA 1 (grass?) $01:4430"),
    (0x014530, 90, "PISTA 2 (clay?) $01:4530"),
    (0x0145E0, 90, "PISTA 3 (hard?) $01:45E0"),
    (0x014690, 90, "PISTA 4 (resort/playa?) $01:4690"),
    (0x014740, 90, "PISTA 5 $01:4740"),
    (0x0147C0, 90, "PISTA 6 $01:47C0"),
    (0x014820, 90, "PISTA 7 $01:4820"),
    (0x014880, 70, "PISTA 8 $01:4880"),
]:
    disasm(a, n, t)

print()
print("=" * 84)
print("BYTES CRUDOS 0x014400..0x014900")
print("=" * 84)
for base in range(0x014400, 0x014900, 16):
    fila = d[base:base + 16]
    print(f"  {base:06X}  {fila.hex(' ')}")
