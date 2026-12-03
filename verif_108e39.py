"""verif_108e39.py - Resuelve la base ausente $08 (VOLLEY(L)) en $8CEB:
  A) todos los sitios que escriben $108E (Y o absoluto)
  B) desensamblado $01AC80..$01ACD0 -> base real de $01ACC6
  C) $01AD00..$01ADA0 (escrituras $01AD08/$01AD37/$01AD93)
  D) $01AE20..$01AE40 ($01AE39) y $01A580..$01A5A0 ($01A597)
Salida a $env:TEMP\\verif_108e39.txt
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
out = Path(r"C:\Users\gab3\AppData\Local\Temp\verif_108e39.txt")


def w(s=""):
    with out.open("a", encoding="utf-8") as f:
        f.write(s + "\n")


def dump(titulo, a, b, maxins=200):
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

# A) escrituras de $108E
w("=== A) escrituras STA $108E (abs $8E 10 / con ,Y $99 8E 10) ===")
for pat, nom in ((b"\x99\x8e\x10", "STA $108E,Y"),
                 (b"\x8d\x8e\x10", "STA $108E"),
                 (b"\x8e\x8e\x10", "STX $108E"),
                 (b"\x8c\x8e\x10", "STY $108E")):
    i = 0
    hits = []
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        hits.append(r.offset_to_addr(i))
        i += 1
    w("  %-14s %d %s" % (nom, len(hits),
                         ["$%06X" % h for h in hits[:20]]))
w()

dump("B) $01AC80..$01ACD0", 0x01AC80, 0x01ACD0)
dump("C1) $01ACF0..$01AD40", 0x01ACF0, 0x01AD40)
dump("C2) $01AD80..$01ADA0", 0x01AD80, 0x01ADA0)
dump("D1) $01AE18..$01AE40", 0x01AE18, 0x01AE40)
dump("D2) $01A580..$01A5A0", 0x01A580, 0x01A5A0)

print("OK ->", out)
