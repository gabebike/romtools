"""Desensambla $B520..$B560 para cerrar el almacenamiento final."""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snes import SNESRom          # noqa: E402
from disasm import disasm_range   # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

addr = 0x81B520
ins = disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(addr), 40)
for i in ins:
    o = r.to_offset(i.addr)
    print(f"  {i.addr:06X}  {d[o:o + i.size].hex(' '):<12}  {i.text}")
