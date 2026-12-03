"""lee_07f0.py - Quien consume $07F0 (destino VRAM) y $0090 (flag DMA)
programados por $018D4A, para §39.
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

# todos los 'f0 07' con el byte anterior = opcode de lectura absoluta
OPS_ABS = {0xAD: "LDA", 0xBD: "LDA ,X", 0xB9: "LDA ,Y", 0xCD: "CMP",
           0xEC: "CPX", 0xCC: "CPY", 0x2C: "BIT", 0x0C: "TSB",
           0x1C: "TRB", 0xDF: "LDA long,X", 0xAF: "LDA long"}
print("=== 'f0 07' precedidos por opcode de lectura ===")
i = 0
n = 0
while True:
    i = d.find(b"\xf0\x07", i)
    if i < 0:
        break
    op = d[i - 1] if i > 0 else 0
    if op in OPS_ABS:
        print("  $%06X  %s $07F0" % (r.offset_to_addr(i - 1), OPS_ABS[op]))
        n += 1
    i += 1
print("  total %d" % n)

print()
print("=== STA $2116 / STA $2117 (VMADD) con contexto ===")
for pat, nom in ((b"\x8d\x16\x21", "STA $2116"), (b"\x8d\x17\x21", "STA $2117")):
    i = 0
    hits = []
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        hits.append(r.offset_to_addr(i))
        i += 1
    print("%-12s %d  %s" % (nom, len(hits), ["$%06X" % h for h in hits[:12]]))

print()
print("=== $008193 (caller de la copia $8F50): contexto ===")
for x in disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(0x008180), 12, m=1, x=1):
    o = r.to_offset(x.addr)
    b = d[o:o + x.size]
    print("  %06X  %-12s  %s" % (x.addr, b.hex(" "), x.text))
    if x.addr >= 0x008198:
        break
