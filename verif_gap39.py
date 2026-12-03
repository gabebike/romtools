"""verif_gap39.py - Cierra el hueco VOLLEY(L) en la ruta del nombre:
  A) desensambla los 2 escritores de $108E ($0190CE, $01B989) -> rango real
  B) barrido de BRL ($82) y JML ($5C) en banco 01 que aterricen en $018C87
     (unico bypass posible de $8CEB antes de $8D4A)
  C) LDA $10 (85 10 no; a5 10) lectores y STA $10 (85 10) escritores, con
     contexto, para identificar la variable global $10
Salida a $env:TEMP\\verif_gap39.txt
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
out = Path(r"C:\Users\gab3\AppData\Local\Temp\verif_gap39.txt")


def w(s=""):
    with out.open("a", encoding="utf-8") as f:
        f.write(s + "\n")


def dump(titulo, a, b, maxins=60):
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

dump("A1) escritor $108E #1 en $0190CE", 0x0190A0, 0x0190E0)
dump("A2) escritor $108E #2 en $01B989", 0x01B950, 0x01B9A0)

# B) barrido de BRL/JML en banco 01 hacia $018C87 / $018C84
w("=== B) BRL ($82) y JML ($5C) en banco 01 con destino $018C87/$018C84 ===")
base01 = r.to_offset(0x018000)
encontrados = []
for off in range(base01, base01 + 0x8000 - 3):
    b0 = d[off]
    if b0 == 0x82:          # BRL: dest = addr+3+int16
        rel = d[off + 1] | (d[off + 2] << 8)
        if rel & 0x8000:
            rel -= 0x10000
        addr = r.offset_to_addr(off)
        dest = (addr + 3 + rel) & 0xFFFFFFFF
        if dest in (0x018C87, 0x018C84):
            encontrados.append(("BRL", addr, dest))
    elif b0 == 0x5C:        # JML abs long
        dest = d[off + 1] | (d[off + 2] << 8) | (d[off + 3] << 16)
        if dest in (0x018C87, 0x018C84):
            encontrados.append(("JML", r.offset_to_addr(off), dest))
if encontrados:
    for nom, a, dest in encontrados:
        w("  %s en $%06X -> $%06X" % (nom, a, dest))
else:
    w("  (ninguno: no hay bypass de $8CEB hacia $8D4A)")
w()

# C) $10: escritores STA $10 (85 10) con contexto corto
w("=== C) primeros STA $10 (85 10) con contexto ===")
hits = []
i = 0
while len(hits) < 14:
    i = d.find(b"\x85\x10", i)
    if i < 0:
        break
    addr = r.offset_to_addr(i)
    if 0x008000 <= addr <= 0x03FFFF:
        hits.append(addr)
    i += 1
for a in hits:
    w("  --- STA $10 en $%06X ---" % a)
    for ins in disasm_range(d, r.to_offset, r.offset_to_addr,
                            r.to_offset(max(0, a - 8)), 8, m=1, x=1):
        o = r.to_offset(ins.addr)
        bb = d[o:o + ins.size]
        marca = ">>" if ins.addr == a else "  "
        w("   %s %06X  %-12s  %s" % (marca, ins.addr, bb.hex(" "), ins.text))
        if ins.addr >= a:
            break
w()

print("OK ->", out)
