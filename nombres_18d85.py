"""nombres_18d85.py - Vuelca la tabla de 24 punteros en $01:8D85 y su
contenido, para ver si ahi estan los nombres de los personajes.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom          # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

print("tabla $01:8D85 (24 words):")
for i in range(24):
    o = r.to_offset(0x018D85) + 2 * i
    w = d[o] | (d[o + 1] << 8)
    # leer cadena en banco 01 (hasta 16 bytes)
    so = r.to_offset(0x010000 + w) if w >= 0x8000 else r.to_offset(w)
    if so is None or so < 0:
        print("  [%2d] ptr=$%04X (fuera de rango)" % (i, w))
        continue
    cad = d[so:so + 16]
    fin = cad.find(0)
    if fin >= 0:
        cad = cad[:fin]
    asc = "".join(chr(b) if 0x20 <= b < 0x7F else "." for b in cad)
    print("  [%2d] ptr=$%04X  bytes=%s  ascii=%r"
          % (i, w, cad[:12].hex(" "), asc))

print()
print("volcado crudo $01:8D85..$01:8DC0:")
o = r.to_offset(0x018D85)
print(" ", d[o:o + 0x40].hex(" "))
