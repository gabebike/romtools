"""tabla_fuente.py - Busca la tabla ASCII->tile: T[0x20]=0x20 (space) y
T[0x41..0x5A] consecutivos (A-Z). Devuelve candidatos con su offset.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom          # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

cands = []
for off in range(0, len(d) - 0x60):
    # A-Z consecutivos
    a = d[off + 0x41]
    if not all(d[off + 0x41 + i] == (a + i) & 0xFF for i in range(26)):
        continue
    # space
    sp = d[off + 0x20]
    cands.append((off, a, sp))

print(f"candidatos ASCII-indexed con A-Z consecutivos: {len(cands)}")
for off, a, sp in cands[:40]:
    addr = r.offset_to_addr(off)
    print(f"  offset ${off:06X} addr ${addr:06X} (banco {off // 0x8000:02X})  "
          f"'A'->{a:02X}  ' '->{sp:02X}")

# también: tablas donde A-Z consecutivos pero base distinta (index = tile-0x20)
print()
print("Busqueda de rango de 26 bytes consecutivos ascendentes (letras) en bancos 00-03,06-0F:")
found = 0
for off in range(0, 0x100 * 0x8000):
    b = d[off:off + 26]
    if len(b) < 26:
        break
    if all((b[i + 1] - b[i]) & 0xFF == 1 for i in range(25)) and 0x80 <= b[0] <= 0xB0:
        addr = r.offset_to_addr(off)
        print(f"  ${addr:06X} (banco {off // 0x8000:02X}): {b[0]:02X}..{b[-1]:02X}")
        found += 1
        if found >= 25:
            break
