"""punteros_y_nombres.py - (a) 26 words en $01:8000 (punteros P por V);
(b) bloques completos de 0x20 B de cada nombre de golpe ($8DB5..).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom          # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data


def word(addr):
    o = r.to_offset(addr)
    return d[o] | (d[o + 1] << 8)


print("=== punteros P: $01:8000 + 2*V (26 words) ===")
for v in range(26):
    p = word(0x018000 + 2 * v)
    esperado = 0x806B + v * 0x37
    marca = "  == $806B+V*$37" if p == esperado else ""
    print("  V%02d  P=$%04X%s" % (v, p, marca))

print()
print("=== bloques de nombre de golpe (0x20 B c/u, 16 pares) ===")
ptrs = [word(0x018D85 + 2 * i) for i in range(24)]
for i, p in enumerate(ptrs):
    o = 0x8000 + (p & 0x7FFF)
    b = d[o:o + 0x20]
    glifos = []
    for k in range(0, 0x20, 2):
        g, a = b[k], b[k + 1]
        if g == 0x40:
            glifos.append("_")
        elif 0x20 <= g < 0x7F:
            glifos.append(chr(g))
        else:
            glifos.append("<%02X>" % g)
    print("  [%2d] $%04X  %s   | %s" % (i, p, "".join(glifos),
                                        b.hex(" ")))
