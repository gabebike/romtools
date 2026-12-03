"""bytes_8d4a.py - Bytes crudos de $018D4A..$018D84 + busqueda de
lecturas de $07F0, para fijar el desensamblado correcto de §39.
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

ini = r.to_offset(0x018D4A)
fin = r.to_offset(0x018D85)
b = d[ini:fin]
print("bytes $018D4A..$018D84 (%d):" % len(b))
for i in range(0, len(b), 16):
    print("  $%04X  %s" % (0x8D4A + i, b[i:i + 16].hex(" ")))

print()
print("=== lecturas de $07F0 (opcodes AD/BD/B9/AF/B1/F1 etc.) ===")
for pat, nom in ((b"\xad\xf0\x07", "LDA $07F0"),
                 (b"\xbd\xf0\x07", "LDA $07F0,X"),
                 (b"\xb9\xf0\x07", "LDA $07F0,Y"),
                 (b"\xaf\xf0\x07", "LDA $07F0 long"),
                 (b"\xcd\xf0\x07", "CMP $07F0"),
                 (b"\xc9", "CMP inmediado (contexto)")):
    if nom.startswith("CMP inmediado"):
        continue
    i = 0
    hits = []
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        hits.append("$%06X" % r.offset_to_addr(i))
        i += 1
    print("%-16s %s" % (nom, hits[:10] if hits else "NINGUNO"))

print()
print("=== $0390E3 (otro STX $07F0): 12 instrucciones ===")
for x in disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(0x0390D0), 12, m=1, x=1):
    o = r.to_offset(x.addr)
    bb = d[o:o + x.size]
    print("  %06X  %-12s  %s" % (x.addr, bb.hex(" "), x.text))
    if x.addr >= 0x0390E5:
        break
