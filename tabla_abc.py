"""tabla_abc.py - Busca la tabla A-Z (26 bytes estrictamente crecientes dentro
de 0x80..0xC0) en toda la ROM: es el mapa letra->tile del editor de nombres.
Tambien busca la inversa (tile->letra) como rangos.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom          # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

found = []
n = len(d)
for off in range(n - 26):
    b0 = d[off]
    if not (0x80 <= b0 <= 0xB0):
        continue
    ok = True
    prev = b0
    for i in range(1, 26):
        v = d[off + i]
        if not (prev < v <= 0xC5):
            ok = False
            break
        prev = v
    if ok:
        found.append(off)

print(f"candidatos tabla A-Z creciente (0x80..0xC5): {len(found)}")
for off in found[:30]:
    addr = r.offset_to_addr(off)
    vals = d[off:off + 26]
    print(f"  ${addr:06X} (banco {off // 0x8000:02X}): "
          f"{' '.join(f'{v:02X}' for v in vals)}")

# También: tabla con espacios/dígitos ASCII alrededor (index ASCII)
print()
print("Candidatos con T[0x20]==0x20 (space) y A-Z creciente:")
c2 = 0
for off in found:
    if off + 0x5A < len(d) and d[off + 0x20] == 0x20:
        vals = [d[off + 0x41 + i] for i in range(26)]
        if all(vals[i] < vals[i + 1] for i in range(25)):
            addr = r.offset_to_addr(off)
            print(f"  ${addr:06X} (banco {off // 0x8000:02X}): "
                  f"{' '.join(f'{v:02X}' for v in vals)}")
            c2 += 1
print(f"  total: {c2}")
