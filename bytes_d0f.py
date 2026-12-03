"""bytes_d0f.py - Bytes crudos $018D0F..$018D1C para confirmar LDX #$000C (no #$0008)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom          # noqa: E402
from disasm import disasm_range   # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
out = Path(r"C:\Users\gab3\AppData\Local\Temp\bytes_d0f.txt")

with out.open("w", encoding="utf-8") as f:
    o = r.to_offset(0x018D0F)
    f.write("bytes $018D0F..: %s\n\n" % d[o:o + 16].hex(" "))
    for i in disasm_range(d, r.to_offset, r.offset_to_addr,
                          r.to_offset(0x018D0F), 10, m=1, x=1):
        oo = r.to_offset(i.addr)
        bb = d[oo:oo + i.size]
        f.write("  %06X  %-12s  %s\n" % (i.addr, bb.hex(" "), i.text))

print("OK ->", out)
