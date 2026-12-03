"""editor_campos.py - Desensambla el PLAYER DATA EDITOR $028D52 para ver
que offset del registro (P+$00..) corresponde a cada columna:
NAME / No. / SEX / ARM / HEAD / SWING / COLOR / FORE-BACK / LARGE-SMALL.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom          # noqa: E402
from disasm import disasm_range   # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

ins = disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(0x028D52), 0x160)
for x in ins:
    o = r.to_offset(x.addr)
    print(f"  {x.addr:06X}  {d[o:o+x.size].hex(' '):<14}  {x.text}")
