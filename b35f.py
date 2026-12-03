"""b35f.py - Desensambla $01:B340..$B3C0 (desempaquetador) para confirmar
si lee $7E0000+X con X = offset puro o X = P+offset.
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

ins = disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(0x01B340), 0x80)
for x in ins:
    o = r.to_offset(x.addr)
    print(f"  {x.addr:06X}  {d[o:o+x.size].hex(' '):<14}  {x.text}")
