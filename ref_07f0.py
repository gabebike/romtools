"""ref_07f0.py - Todas las referencias a $07F0 (y $07F1) en la ROM, para
decidir si el STX final de $018D7F es de 16 bits (LDX #$6821) u 8 bits
(LDX #$21 + PLA, que descuadra la pila).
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

PATS = [
    (b"\x8e\xf0\x07", "STX $07F0"),
    (b"\x8c\xf0\x07", "STY $07F0"),
    (b"\x8d\xf0\x07", "STA $07F0"),
    (b"\xae\xf0\x07", "LDX $07F0"),
    (b"\xac\xf0\x07", "LDY $07F0"),
    (b"\xad\xf0\x07", "LDA $07F0"),
    (b"\x8f\xf0\x07\x00", "STA $07F0 long"),
    (b"\xaf\xf0\x07\x00", "LDA $07F0 long"),
    (b"\x8f\xf0\x07\x7e", "STA $7E07F0 long"),
    (b"\xc9\xf0\x07", "CMP $07F0"),
]
for pat, nom in PATS:
    i = 0
    hits = []
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        hits.append(r.offset_to_addr(i))
        i += 1
    print("%-18s %2d  %s" % (nom, len(hits), ["$%06X" % h for h in hits[:12]]))

print()
print("=== contexto de cada STA/STX $07F0 (4 instrucciones antes) ===")
vistos = set()
for pat, nom in ((b"\x8e\xf0\x07", "STX"), (b"\x8d\xf0\x07", "STA"),
                 (b"\x8c\xf0\x07", "STY"), (b"\x8f\xf0\x07\x00", "STAl")):
    i = 0
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        addr = r.offset_to_addr(i)
        if addr not in vistos:
            vistos.add(addr)
            ini = max(0, i - 14)
            print("--- %s $%06X ---" % (nom, addr))
            for x in disasm_range(d, r.to_offset, r.offset_to_addr, ini, 6):
                o = r.to_offset(x.addr)
                b = d[o:o + x.size]
                print("    %06X  %-12s  %s" % (x.addr, b.hex(" "), x.text))
                if x.addr >= addr:
                    break
        i += 1
