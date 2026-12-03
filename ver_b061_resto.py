"""ver_b061_resto.py - Volcado de las entradas 18..33 de la tabla de
despacho $01:B061 y busqueda de quien llama $01:B12B."""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom          # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
o = r.to_offset(0x01B061)
print("entradas 0..33 de $01:B061:")
for i in range(34):
    w = d[o + 2 * i] | (d[o + 2 * i + 1] << 8)
    print("  [%2d] -> $%04X" % (i, w))
print("bytes $B10C..$B11C:", d[r.to_offset(0x01B10C):r.to_offset(0x01B11C)].hex(" "))
print("bytes $B189..$B195:", d[r.to_offset(0x01B189):r.to_offset(0x01B195)].hex(" "))
for p, nm in ((bytes((0x20, 0x2B, 0xB1)), "JSR"),
              (bytes((0x4C, 0x2B, 0xB1)), "JMP")):
    i = 0
    while True:
        i = d.find(p, i)
        if i < 0:
            break
        a = r.offset_to_addr(i)
        if (a >> 16) in (0, 1, 2, 3):
            print("  %s $B12B en $%06X" % (nm, a))
        i += 1
