"""dump_registro.py - Vuelca los primeros 16 bytes del registro de cada V (0..25)
con el emparejamiento (glifo, byte2) para ver el formato del nombre.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom  # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

# punteros $01:8000 + 2*V  (26 palabras LE) -> P
base = r.to_offset(0x018000)
print("V    P      bytes $00..$0F")
print("-" * 100)
for v in range(26):
    p = d[base + 2 * v] | (d[base + 2 * v + 1] << 8)
    off = r.to_offset(0x010000 + p) if p >= 0x8000 else None
    # el registro esta en bank 01 offset p
    off = r.to_offset(0x010000 + p)
    b = d[off:off + 16]
    pairs = ' '.join(f"[{b[i]:02X}/{b[i+1]:02X}]" for i in range(0, 8, 2))
    print(f"{v:<3} ${p:04X}  {b.hex(' ')}   {pairs}")

print()
print("Comparacion byte2 por glifo (pares glyph->byte2):")
from collections import defaultdict
m = defaultdict(set)
for v in range(26):
    p = d[base + 2 * v] | (d[base + 2 * v + 1] << 8)
    off = r.to_offset(0x010000 + p)
    b = d[off:off + 8]
    for i in range(0, 8, 2):
        m[b[i]].add(b[i + 1])
for g in sorted(m):
    flag = "  <== INCONSISTENTE" if len(m[g]) > 1 else ""
    print(f"  glifo ${g:02X} ({g:3}) -> {sorted(hex(x) for x in m[g])}{flag}")
