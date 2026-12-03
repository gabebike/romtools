"""verif_ceb39.py - Desensambla $018C84..$018D4A completo (cadena nombre):
$8C87 = caller de $8D4A; $8CEB = escritor de $10B8; formulas exactas.
Salida a $env:TEMP\\verif_ceb39.txt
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
out = Path(r"C:\Users\gab3\AppData\Local\Temp\verif_ceb39.txt")

def w(s=""):
    with out.open("a", encoding="utf-8") as f:
        f.write(s + "\n")

out.write_text("", encoding="utf-8")

w("=== $018C84..$018D4A ===")
for i in disasm_range(d, r.to_offset, r.offset_to_addr,
                      r.to_offset(0x018C84), 120, m=1, x=1):
    o = r.to_offset(i.addr)
    bb = d[o:o + i.size]
    w("  %06X  %-12s  %s" % (i.addr, bb.hex(" "), i.text))
    if i.addr >= 0x018D4A:
        break

w()
w("=== $018C00..$018C84 (callers de $8C87) ===")
for i in disasm_range(d, r.to_offset, r.offset_to_addr,
                      r.to_offset(0x018C00), 80, m=1, x=1):
    o = r.to_offset(i.addr)
    bb = d[o:o + i.size]
    w("  %06X  %-12s  %s" % (i.addr, bb.hex(" "), i.text))
    if i.addr >= 0x018C87:
        break

w()
w("=== busqueda JSR/JMP $8C87 y $8C84 ===")
for pat, nom in ((b"\x20\x87\x8c", "JSR $8C87"),
                 (b"\x4c\x87\x8c", "JMP $8C87"),
                 (b"\x20\x84\x8c", "JSR $8C84"),
                 (b"\x4c\x84\x8c", "JMP $8C84"),
                 (b"\x22\x87\x8c\x01", "JSL $018C87")):
    i = 0
    hits = []
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        hits.append(r.offset_to_addr(i))
        i += 1
    w("  %-16s %d %s" % (nom, len(hits), ["$%06X" % h for h in hits[:8]]))

w()
w("=== ramas que aterrizan en $018C87 o $018C84 ===")
encontrado = False
for i in disasm_range(d, r.to_offset, r.offset_to_addr,
                      r.to_offset(0x018A00), 900, m=1, x=1):
    if i.addr > 0x018D4A:
        break
    if i.mode in ("rel8", "rel16") and i.text.endswith(("$018C87", "$018C84")):
        w("  %06X  %s" % (i.addr, i.text))
        encontrado = True
if not encontrado:
    w("  (ninguna)")

print("OK ->", out)
