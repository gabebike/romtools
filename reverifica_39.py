"""reverifica_39.py - Re-desensambla con el disasm CORREGIDO las zonas de §39
que podian estar desalineadas por el bug de '(d,s),Y' (2->1 byte de operando):
  A) init $01A0E5..$01A1AF
  B) escrituras $10B8 + lector nombre $018D10..$018D84
  C) $018C50..$018C90 (caller $8D4A)
  D) contexto $01ACC0..$01ACD6 y $01AE90..$01AEA5
  E) lectores $01B3C1/$B3EB/$B405/$B63C contexto
Salida a $env:TEMP\\reverifica39.txt
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom          # noqa: E402
from disasm import disasm_range   # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
out = Path(r"C:\Users\gab3\AppData\Local\Temp\reverifica39.txt")


def w(s=""):
    with out.open("a", encoding="utf-8") as f:
        f.write(s + "\n")


out.write_text("", encoding="utf-8")

zonas = [
    ("A) init $01A0E5..$01A1AF", 0x01A0E5, 0x01A1AF),
    ("B) $10B8 escrituras + nombre $018D10..$018D84", 0x018D10, 0x018D84),
    ("C) caller $8D4A $018C50..$018C90", 0x018C50, 0x018C90),
    ("D1) contexto $01ACC0..$01ACD6", 0x01ACC0, 0x01ACD6),
    ("D2) contexto $01AE90..$01AEA5", 0x01AE90, 0x01AEA5),
    ("E1) $01B3B8..$01B3D0", 0x01B3B8, 0x01B3D0),
    ("E2) $01B3E0..$01B410", 0x01B3E0, 0x01B410),
    ("E3) $01B630..$01B648", 0x01B630, 0x01B648),
    ("F) $01B0A5..$01B0B0 (borde tabla/rutina)", 0x01B0A5, 0x01B0B0),
]

for titulo, a, b in zonas:
    w("=== %s ===" % titulo)
    for i in disasm_range(d, r.to_offset, r.offset_to_addr,
                          r.to_offset(a), 200, m=1, x=1):
        o = r.to_offset(i.addr)
        bb = d[o:o + i.size]
        w("  %06X  %-12s  %s" % (i.addr, bb.hex(" "), i.text))
        if i.addr >= b:
            break
    w()

print("OK ->", out)
