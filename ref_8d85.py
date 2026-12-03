"""ref_8d85.py - Busca referencias a $01:8D85 (tabla de 24 punteros a
nombres de golpe) en la ROM: LDA/JSR/ADC con direccion $8D85, y
referencias a las cadenas $8DB5..$90B4.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom          # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

# direccion little-endian 85 8D
pat = b"\x85\x8d"
i = 0
print("=== referencias a $8D85 (bytes 85 8D) ===")
while True:
    i = d.find(pat, i)
    if i < 0:
        break
    addr = r.offset_to_addr(i)
    ctx = d[max(0, i - 4):i + 4]
    print("  $%06X  ctx=%s" % (addr, ctx.hex(" ")))
    i += 1

print()
print("=== referencias a $8DB5 (bytes B5 8D) ===")
pat = b"\xb5\x8d"
i = 0
while True:
    i = d.find(pat, i)
    if i < 0:
        break
    addr = r.offset_to_addr(i)
    ctx = d[max(0, i - 4):i + 4]
    print("  $%06X  ctx=%s" % (addr, ctx.hex(" ")))
    i += 1
