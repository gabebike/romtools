"""ctx_lectores_10b8.py - Contexto de los 14 lectores de $10B8,Y, para §39.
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

DIRS = [0x018D4E, 0x01AE96, 0x01AFCF, 0x01B03A, 0x01B040, 0x01B1D3,
        0x01B3C1, 0x01B3EB, 0x01B405, 0x01B63C, 0x01B9A8, 0x01C28C,
        0x01C2C0, 0x1BB70E]

for a in DIRS:
    print("=== lector en $%06X ===" % a)
    for i in disasm_range(d, r.to_offset, r.offset_to_addr,
                          r.to_offset(a), 9, m=1, x=1):
        o = r.to_offset(i.addr)
        b = d[o:o + i.size]
        print("  %06X  %-12s  %s" % (i.addr, b.hex(" "), i.text))
    print()
