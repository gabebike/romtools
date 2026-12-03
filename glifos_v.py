"""glifos_v.py - Vuelca los bytes $00..$07 de las 26 V (pares glifo/atributo)
para cruzarlos con los nombres conocidos y deducir el mapa glifo->letra.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom  # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
base = r.to_offset(0x018000)

NOMBRES = ["HELEN", "SUSAN", "JULIE", "ROSE", "CAROL", "MARINA", "KIRSTY",
           "NINA", "MIKE", "DAN", "JOHN", "DARREN", "MATT", "MARK", "PETER",
           "PAUL", "IAN", "TONY", "BRIAN", "STEVE"]

print("V    P      $00 $01 $02 $03 $04 $05 $06 $07   glifos pares   nombre")
print("-" * 90)
for v in range(26):
    p = d[base + 2 * v] | (d[base + 2 * v + 1] << 8)
    off = r.to_offset(0x010000 + p)
    b = d[off:off + 8]
    glifos = [b[i] for i in (0, 2, 4, 6)]
    attrs = [b[i] for i in (1, 3, 5, 7)]
    nom = NOMBRES[v] if v < 20 else ""
    print(f"V{v:<3} ${p:04X}  " + "  ".join(f"{x:02X}" for x in b) +
          "   " + " ".join(f"{x:02X}" for x in glifos) +
          " / " + " ".join(f"{x:02X}" for x in attrs) +
          f"   {nom}")

# volcado con detalle: tambien $08..$0F por si el nombre continua
print()
print("Campos $08..$0F por V:")
print("V    $08 $09 $0A $0B $0C $0D $0E $0F")
for v in range(26):
    p = d[base + 2 * v] | (d[base + 2 * v + 1] << 8)
    off = r.to_offset(0x010000 + p)
    b = d[off + 8:off + 16]
    print(f"V{v:<3} " + "  ".join(f"{x:02X}" for x in b))
