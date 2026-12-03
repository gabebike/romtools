"""dna_8d4a.py - Desensambla $018D4A..$018D84 con flags correctos
(16 bits al entrar; SEP #$20 solo cambia M), para §39.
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

for m, x, etiqueta in ((0, 0, "16/16 al entrar"), (1, 0, "tras SEP #$20 (m=1,x=0)")):
    print("=== %s ===" % etiqueta)
    ins = disasm_range(d, r.to_offset, r.offset_to_addr,
                       r.to_offset(0x018D4A), 30, m=m, x=x)
    for i in ins:
        o = r.to_offset(i.addr)
        b = d[o:o + i.size]
        print("  %06X  %-12s  %s" % (i.addr, b.hex(" "), i.text))
        if i.addr >= 0x018D84:
            break
    print()
