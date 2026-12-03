"""registros_completos.py - Vuelca (a) las cadenas de texto del editor en
$028600..$028660 y (b) los 55 bytes completos del registro de cada V.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom          # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data


def cad(addr, n):
    o = r.to_offset(addr)
    b = d[o:o + n]
    # formato (letra, attr) con attr $20, relleno $40
    out = []
    for i in range(0, len(b) - 1, 2):
        g, a = b[i], b[i + 1]
        if g == 0x40:
            out.append("_")
        elif 0x20 <= g < 0x7F:
            out.append(chr(g))
        else:
            out.append("<%02X>" % g)
    return "".join(out), b


print("=" * 100)
print("CADENAS DEL EDITOR ($028600..$028660) en formato (glifo,attr)")
print("=" * 100)
for addr in range(0x028600, 0x028660, 8):
    s, b = cad(addr, 8)
    print("  $%06X: %s   | %s" % (addr, b.hex(" "), s))

print()
print("=" * 100)
print("REGISTRO COMPLETO (55 B) POR V")
print("=" * 100)
cab = "  V    " + " ".join("%02X" % i for i in range(0x37))
print(cab)
for v in range(26):
    P = 0x806B + v * 0x37
    off = 0x8000 + (P & 0x7FFF)
    b = d[off:off + 0x37]
    fila = "  V%02d  " % v + " ".join("%02X" % x for x in b)
    print(fila)

print()
print("=" * 100)
print("CAMPOS CLAVE INTERPRETADOS")
print("=" * 100)
print("  V   $08 $09 $0A $0B $0C  $0D $0E $0F   $10..$14        $2B..$30 x4")
for v in range(26):
    P = 0x806B + v * 0x37
    off = 0x8000 + (P & 0x7FFF)
    b = d[off:off + 0x37]
    fam = " ".join("%02X" % (x * 4) for x in b[0x2B:0x31])
    print("  V%02d  %02X  %02X  %02X  %02X  %02X   %02X  %02X  %02X   %s   %s"
          % (v, b[8], b[9], b[0x0A], b[0x0B], b[0x0C],
             b[0x0D], b[0x0E], b[0x0F],
             " ".join("%02X" % x for x in b[0x10:0x15]), fam))
