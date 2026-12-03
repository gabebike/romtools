"""dma_8cab.py - Desensambla $018CAB..$8CEA (tras llamar a $8D4A) y barre
toda la ROM por bytes F0 07 con cualquier prefijo (posibles lectores de
$07F0 en modos no cubiertos). Para §39.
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

print("=== $018CAB..$018D49 (gatillo tras $8D4A) ===")
for i in disasm_range(d, r.to_offset, r.offset_to_addr,
                      r.to_offset(0x018CAB), 120, m=1, x=1):
    o = r.to_offset(i.addr)
    b = d[o:o + i.size]
    print("  %06X  %-12s  %s" % (i.addr, b.hex(" "), i.text))
    if i.addr >= 0x018D49:
        break

print()
print("=== bytes F0 07 con prefijo (posibles $07F0) ===")
pref = {0xAD: "LDA abs", 0xBD: "LDA abs,X", 0xB9: "LDA abs,Y",
        0x9C: "STZ abs", 0x1C: "TRB abs", 0x0C: "TSB abs",
        0xC9: "CMP imm(!)", 0xE9: "SBC imm(!)", 0x69: "ADC imm(!)",
        0x29: "AND imm(!)", 0x49: "EOR imm(!)", 0x8D: "STA abs",
        0x9D: "STA abs,X", 0x99: "STA abs,Y", 0x3C: "BIT abs,X",
        0xBC: "LDY abs,X", 0xBE: "LDX abs,Y", 0x1E: "ASL abs,X",
        0x3E: "ROL abs,X", 0x5E: "LSR abs,X", 0x7E: "ROR abs,X",
        0xDE: "DEC abs,X", 0xFE: "INC abs,X", 0xDF: "CMP abs,X",
        0x59: "EOR abs,Y", 0x39: "AND abs,Y", 0x79: "ADC abs,Y",
        0xF9: "SBC abs,Y", 0xD9: "CMP abs,Y", 0x7C: "JMP (abs,X)"}
i = 0
n = 0
while True:
    i = d.find(b"\xf0\x07", i)
    if i < 0:
        break
    if i >= 1:
        pb = d[i - 1]
        if pb in pref:
            a = r.offset_to_addr(i - 1)
            print("  $%06X  %02X F0 07  %s" % (a, pb, pref[pb]))
            n += 1
    i += 1
print("total candidatos:", n)
