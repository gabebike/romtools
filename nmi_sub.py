"""nmi_sub.py - Subrutinas del NMI $82E1/$8317/$8354/$83D8: buscan lectura
de $07F0 (abs o via DP=$0700 -> LDA $F0) y el gatillo DMA $420B.
Para §39.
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

for a, fin in ((0x0082E1, 0x008316), (0x008317, 0x008353),
               (0x008354, 0x0083D7), (0x0083D8, 0x008440)):
    print("=== $%04X..$%04X ===" % (a, fin))
    for i in disasm_range(d, r.to_offset, r.offset_to_addr,
                          r.to_offset(a), 140, m=1, x=1):
        o = r.to_offset(i.addr)
        b = d[o:o + i.size]
        print("  %06X  %-12s  %s" % (i.addr, b.hex(" "), i.text))
        if i.addr >= fin:
            break
    print()
