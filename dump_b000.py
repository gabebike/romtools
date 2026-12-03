"""dump_b000.py - Desensambla $01B000..$01B1A0 alineado (despacho completo
+ destinos 0..33) con el disasm corregido. Para re-verificar §39.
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

for i in disasm_range(d, r.to_offset, r.offset_to_addr,
                      r.to_offset(0x01B000), 400, m=1, x=1):
    o = r.to_offset(i.addr)
    b = d[o:o + i.size]
    print("  %06X  %-12s  %s" % (i.addr, b.hex(" "), i.text))
    if i.addr >= 0x01B1A0:
        break
