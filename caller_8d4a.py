"""caller_8d4a.py - Caller de $018D4A + lectores de $07F0 en TODOS los
modos de direccion (directo $AD, indexados $BD/$B9, long $AF, indirecto
via $F0 con DP=$0700). Para §39.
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

# --- callers de $8D4A (JSR/JSL) ---
print("=== callers de $018D4A ===")
for pat, nom in ((b"\x20\x4a\x8d", "JSR $8D4A"),
                 (b"\x22\x4a\x8d", "JSL $8D4A")):
    i = 0
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        a = r.offset_to_addr(i)
        print("%-10s en $%06X" % (nom, a))
        ini = max(0, i - 12)
        for x in disasm_range(d, r.to_offset, r.offset_to_addr, ini, 8, m=1, x=1):
            o = r.to_offset(x.addr)
            b = d[o:o + x.size]
            print("    %06X  %-12s  %s" % (x.addr, b.hex(" "), x.text))
            if x.addr >= a + 3:
                break
        print()
        i += 1

# --- lectores de $07F0 en todos los modos ---
print("=== lectores/escritores $07F0 (todos los modos) ===")
pats = [
    (b"\xad\xf0\x07", "LDA/CMP/... $07F0 (abs)"),
    (b"\xbd\xf0\x07", "... $07F0,X"),
    (b"\xb9\xf0\x07", "... $07F0,Y"),
    (b"\xaf\xf0\x07\x7e", "... $7E07F0 (long)"),
    (b"\x9c\xf0\x07", "STZ $07F0"),
    (b"\x1c\xf0\x07", "TRB $07F0"),
    (b"\x0c\xf0\x07", "TSB $07F0"),
]
for pat, nom in pats:
    i = 0
    hits = []
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        hits.append(r.offset_to_addr(i))
        i += 1
    print("%-24s %2d  %s" % (nom, len(hits), ["$%06X" % h for h in hits[:12]]))

# lectores direct-page $F0 con D=$0700 (LDA $F0 = A5 F0) -> demasiado
# frecuente; acotamos a bancos 00-03 y miramos contexto de 2 instrs
print()
print("=== LDA/ADC $F0 direct-page (candidatos D=$0700) ===")
cnt = 0
i = 0
while True:
    i = d.find(b"\xa5\xf0", i)
    if i < 0:
        break
    a = r.offset_to_addr(i)
    if 0x000000 <= i < 0x200000:   # bancos 00-03
        cnt += 1
        if cnt <= 24:
            for x in disasm_range(d, r.to_offset, r.offset_to_addr, i, 3, m=1, x=1):
                o = r.to_offset(x.addr)
                b = d[o:o + x.size]
                print("    %06X  %-12s  %s" % (x.addr, b.hex(" "), x.text))
                break
    i += 1
print("total A5 F0 en bancos 00-03:", cnt)
