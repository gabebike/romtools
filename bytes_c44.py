"""bytes_c44.py - Bytes crudos $018C43..$018C4C para fijar el alineamiento
de la entrada de la rutina del nombre ($8C45 vs $8C44).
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
out = Path(r"C:\Users\gab3\AppData\Local\Temp\bytes_c44.txt")

with out.open("w", encoding="utf-8") as f:
    o = r.to_offset(0x018C43)
    b = d[o:o + 16]
    f.write("bytes $018C43..: %s\n\n" % b.hex(" "))
    f.write("--- desde $018C45 (entrada de codigo) ---\n")
    for i in disasm_range(d, r.to_offset, r.offset_to_addr,
                          r.to_offset(0x018C45), 12, m=1, x=1):
        oo = r.to_offset(i.addr)
        bb = d[oo:oo + i.size]
        f.write("  %06X  %-12s  %s\n" % (i.addr, bb.hex(" "), i.text))

print("OK ->", out)
