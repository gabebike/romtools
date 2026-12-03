"""consolida_39.py - Vuelco final para §39:
  A) las 34 palabras de la tabla $01:B061
  B) desensamblaje $01B105..$01B160 (destinos entradas 0..3 y 20..29)
  C) los 44 slots $01:8601..$86B0 con valores + cuales son (0,0,0,0)
  D) contexto de TODOS los lectores de $10B8,Y
Salida a $env:TEMP\\consolida39.txt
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
out = Path(r"C:\Users\gab3\AppData\Local\Temp\consolida39.txt")


def w(s=""):
    with out.open("a", encoding="utf-8") as f:
        f.write(s + "\n")


out.write_text("", encoding="utf-8")

# A) tabla de 34 words en $01:B061
w("=== A) tabla $01:B061 (34 words) ===")
for i in range(34):
    o = r.to_offset(0x01B061 + 2 * i)
    v = d[o] | (d[o + 1] << 8)
    w("  [%2d] $%04X" % (i, v))
w()

# B) destinos $B105..$B160
w("=== B) $01B105..$01B160 ===")
for i in disasm_range(d, r.to_offset, r.offset_to_addr,
                      r.to_offset(0x01B105), 200, m=1, x=1):
    o = r.to_offset(i.addr)
    b = d[o:o + i.size]
    w("  %06X  %-12s  %s" % (i.addr, b.hex(" "), i.text))
    if i.addr >= 0x01B160:
        break
w()

# C) 44 slots
w("=== C) slots $01:8601..$86B0 (44 x 4 B) ===")
ceros = []
for k in range(44):
    a = 0x018601 + 4 * k
    o = r.to_offset(a)
    v = list(d[o:o + 4])
    marca = "  <-- TODO CERO" if v == [0, 0, 0, 0] else ""
    if v == [0, 0, 0, 0]:
        ceros.append("$%04X" % (0x8601 + 4 * k))
    w("  $%04X slot%2d  %s%s" % (0x8601 + 4 * k, k,
                                 " ".join("%02X" % x for x in v), marca))
w("  slots (0,0,0,0): %s" % ", ".join(ceros))
w()

# D) lectores de $10B8
w("=== D) lectores de $10B8,Y ===")
pats = ((b"\xb9\xb8\x10", "LDA"), (b"\xbe\xb8\x10", "LDX"),
        (b"\xbc\xb8\x10", "LDY"), (b"\xd9\xb8\x10", "CMP"),
        (b"\x79\xb8\x10", "ADC"), (b"\x39\xb8\x10", "AND"),
        (b"\x99\xb8\x10", "STA"))
sitios = []
for pat, nom in pats:
    i = 0
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        sitios.append((r.offset_to_addr(i), nom))
        i += 1
for a, nom in sorted(set(sitios)):
    w("--- %s en $%06X ---" % (nom, a))
    for x in disasm_range(d, r.to_offset, r.offset_to_addr,
                          max(0, r.to_offset(a) - 6), 8, m=1, x=1):
        o = r.to_offset(x.addr)
        b = d[o:o + x.size]
        w("    %06X  %-12s  %s" % (x.addr, b.hex(" "), x.text))
        if x.addr >= a + 3:
            break
    w()

print("OK ->", out)
