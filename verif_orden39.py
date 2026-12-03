"""verif_orden39.py - Orden de ejecucion: $01ACC6 (dispatch) vs $8CEB (nombre):
  A) todas las apariciones de JMP ($B061,X) = 7C 61 B0
  B) desensamblado $01B020..$01B060 (montaje del despacho)
  C) desensamblado $018B80..$018C44 (arranque de la rutina que contiene
     la cadena del nombre $018C84) -> buscar JSR/JMP al despacho ANTES
  D) JSR/JMP en banco 01 con destino $B000..$B060 (callers del despacho)
Salida a $env:TEMP\\verif_orden39.txt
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
out = Path(r"C:\Users\gab3\AppData\Local\Temp\verif_orden39.txt")


def w(s=""):
    with out.open("a", encoding="utf-8") as f:
        f.write(s + "\n")


def dump(titulo, a, b, maxins=90):
    w("=== %s ===" % titulo)
    for i in disasm_range(d, r.to_offset, r.offset_to_addr,
                          r.to_offset(a), maxins, m=1, x=1):
        o = r.to_offset(i.addr)
        bb = d[o:o + i.size]
        w("  %06X  %-12s  %s" % (i.addr, bb.hex(" "), i.text))
        if i.addr >= b:
            break
    w()


out.write_text("", encoding="utf-8")

# A) JMP (abs,X)
w("=== A) JMP ($B061,X) = 7C 61 B0 ===")
i = 0
while True:
    i = d.find(b"\x7c\x61\xb0", i)
    if i < 0:
        break
    w("  en $%06X" % r.offset_to_addr(i))
    i += 1
w()

dump("B) $01B020..$01B060", 0x01B020, 0x01B060)
dump("C) $018B80..$018C44", 0x018B80, 0x018C44, maxins=120)

# D) JSR/JMP banco 01 -> $B000..$B060
w("=== D) JSR/JMP (banco 01) con destino $B000..$B060 ===")
hits = []
for i in range(len(d) - 3):
    if d[i] in (0x20, 0x4C) and d[i + 2] == 0xB0 and 0x00 <= d[i + 1] <= 0x60:
        addr = r.offset_to_addr(i)
        if 0x018000 <= addr <= 0x01FFFF:
            hits.append((addr, "JSR" if d[i] == 0x20 else "JMP",
                         d[i + 1] | 0xB000))
for a, nom, dest in hits:
    w("  %s $%06X -> %s $%04X" % (nom, a, nom, dest))
if not hits:
    w("  (ninguno)")
w()

print("OK ->", out)
