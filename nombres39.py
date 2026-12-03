"""nombres39.py - Vuelca los 24 nombres de $018D85 como texto legible
(bloques de 0x20 B = 16 tiles: par (tile,attr), tile ASCII con $40=espacio).
Salida a $env:TEMP\\nombres39.txt
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom          # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
out = Path(r"C:\Users\gab3\AppData\Local\Temp\nombres39.txt")


def w(s=""):
    with out.open("a", encoding="utf-8") as f:
        f.write(s + "\n")


out.write_text("", encoding="utf-8")


def bloque_a_texto(b: bytes) -> str:
    # pares (tile, attr); el tile es ASCII con $40 = espacio
    chars = []
    for i in range(0, len(b), 2):
        t = b[i]
        if t == 0x40:
            chars.append(" ")
        elif 0x20 <= t < 0x7F:
            chars.append(chr(t))
        else:
            chars.append("<%02X>" % t)
    return "".join(chars).rstrip()


w("=== 24 nombres en $018D85 ===")
for n in range(24):
    o = r.to_offset(0x018D85 + n * 2)
    ptr = d[o] | (d[o + 1] << 8)
    o2 = r.to_offset((0x01 << 16) | ptr)
    bloq = d[o2:o2 + 32]
    txt = bloque_a_texto(bloq)
    w("  [%2d] ptr=$%04X  '%s'" % (n, ptr, txt))

print("OK ->", out)
