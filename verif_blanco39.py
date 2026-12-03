"""verif_blanco39.py - ¿V=$30..$3A (fuera de la tabla de 24 punteros) produce
nombre en blanco?  Vuelca 32 bytes desde cada fuente DMA resultante:
  X=48..58 -> palabra en $8D85+X -> fuente $01:<palabra>
Y ademas los bytes en $01:2045..$2075 para ver si la zona es cero.
Salida a $env:TEMP\\verif_blanco39.txt
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom          # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
out = Path(r"C:\Users\gab3\AppData\Local\Temp\verif_blanco39.txt")


def w(s=""):
    with out.open("a", encoding="utf-8") as f:
        f.write(s + "\n")


out.write_text("", encoding="utf-8")

w("=== fuentes DMA para X=48..58 (V=$30..$3A) ===")
for x in range(48, 60, 2):
    o = r.to_offset(0x018D85 + x)
    ptr = d[o] | (d[o + 1] << 8)
    o2 = r.to_offset(0x010000 + ptr) if False else r.to_offset(
        ((0x01 << 16) | ptr))
    bloq = d[o2:o2 + 32]
    ceros = all(b == 0 for b in bloq)
    w("  X=%2d ptr=$%04X  bytes: %s  %s" % (
        x, ptr, bloq.hex(" "),
        "<-- TODO CERO (nombre en blanco)" if ceros else ""))
w()

w("=== $01:2040..$2080 (zona de las fuentes) ===")
o = r.to_offset((0x01 << 16) | 0x2040)
b = d[o:o + 0x40]
for i in range(0, len(b), 16):
    w("  %04X: %s" % (0x2040 + i, b[i:i + 16].hex(" ")))
w()

w("=== contraste: bloque 0 (nombre valido) $01:8DB5 ===")
o = r.to_offset((0x01 << 16) | 0x8DB5)
b = d[o:o + 32]
w("  %s" % b.hex(" "))

print("OK ->", out)
