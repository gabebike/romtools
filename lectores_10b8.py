"""lectores_10b8.py - Contexto de $01ACC6 + todos los lectores de
$10B8,Y (indice de golpe), para §39.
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


def ver(ini, fin, titulo, m=1, x=1):
    print("=== %s ===" % titulo)
    for i in disasm_range(d, r.to_offset, r.offset_to_addr,
                          r.to_offset(ini), 60, m=m, x=x):
        o = r.to_offset(i.addr)
        b = d[o:o + i.size]
        print("  %06X  %-12s  %s" % (i.addr, b.hex(" "), i.text))
        if i.addr >= fin:
            break
    print()


ver(0x01AC90, 0x01ACD6, "$01AC90..$01ACD6 (contexto de $01ACC6)")

# lectores: B9 B8 10 = LDA $10B8,Y ; BE B8 10 = LDX $10B8,Y
print("=== lectores de $10B8,Y ===")
for pat, nom in ((b"\xb9\xb8\x10", "LDA $10B8,Y"),
                 (b"\xbe\xb8\x10", "LDX $10B8,Y"),
                 (b"\xbc\xb8\x10", "LDY $10B8,Y"),
                 (b"\xd9\xb8\x10", "CMP $10B8,Y"),
                 (b"\xdd\xb8\x10", "CMP $10B8,X"),
                 (b"\x79\xb8\x10", "ADC $10B8,Y"),
                 (b"\x39\xb8\x10", "AND $10B8,Y")):
    i = 0
    hits = []
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        hits.append(r.offset_to_addr(i))
        i += 1
    print("%-16s %2d  %s" % (nom, len(hits), ["$%06X" % h for h in hits]))
