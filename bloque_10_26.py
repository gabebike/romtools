"""bloque_10_26.py - Busca lectores del bloque P+$10..$26 (23 bytes) del
registro de personaje. Escanea todos los opcodes abs,X / abs,Y que leen
memoria ($xx nn 00) con nn en $10..$26, suponiendo X o Y = P.
Tambien volcado $10..$26 por V para ver si hay variacion.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom  # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

# opcodes abs,X / abs,Y que LEEN
LEEMAS_X = {0x1D, 0x3D, 0x5D, 0x7D, 0xBD, 0xDD, 0xFD, 0xBC, 0x3C}
LEEMAS_Y = {0x19, 0x39, 0x59, 0x79, 0xB9, 0xD9, 0xF9, 0xBB}
NOMBRES = {0x1D: "ORA", 0x3D: "AND", 0x5D: "EOR", 0x7D: "ADC",
           0xBD: "LDA", 0xDD: "CMP", 0xFD: "SBC", 0xBC: "LDY",
           0x19: "ORA", 0x39: "AND", 0x59: "EOR", 0x79: "ADC",
           0xB9: "LDA", 0xD9: "CMP", 0xF9: "SBC", 0xBB: "LDX"}

hits = []
for i in range(len(d) - 2):
    op = d[i]
    if op in LEEMAS_X or op in LEEMAS_Y:
        nn = d[i + 1]
        if d[i + 2] == 0x00 and 0x10 <= nn <= 0x26:
            a = r.offset_to_addr(i)
            if (a >> 16) in (0x00, 0x01, 0x02, 0x03):
                idx = "X" if op in LEEMAS_X else "Y"
                hits.append((a, op, nn, idx))

print(f"LECTORES $00nn,{'X/Y'} con nn=$10..$26: {len(hits)}")
for a, op, nn, idx in hits:
    print(f"  ${a:06X}  {NOMBRES[op]:<4} ${nn:02X},{idx}")

# variacion del bloque $10..$26 por V
print()
print("Bloque $10..$26 por V (23 bytes):")
base = r.to_offset(0x018000)
print("V    " + " ".join(f"{x:02X}" for x in range(0x10, 0x27)))
filas = []
for v in range(26):
    p = d[base + 2 * v] | (d[base + 2 * v + 1] << 8)
    off = r.to_offset(0x010000 + p)
    b = d[off + 0x10:off + 0x27]
    filas.append(b)
    print(f"V{v:<3} " + " ".join(f"{x:02X}" for x in b))

print()
for j in range(0x17):
    vals = sorted(set(f[j] for f in filas))
    print(f"  +${0x10 + j:02X}: {len(vals):>2} valores distintos  "
          + (str(vals) if len(vals) <= 12 else ""))
