"""cola_slots.py - Escrituras en los slots $07F2,$07F4,$07F6,$07F8,$07FA,
$07FC (STA/STX/STY abs, STA abs,X/Y). Para §39.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom          # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

OP = {0x8D: "STA", 0x8E: "STX", 0x8C: "STY", 0x9C: "STZ",
      0x9D: "STA,abs,X", 0x99: "STA,abs,Y", 0x9E: "STZ,abs,X",
      0x9F: "STA,abs,X long"}

for lo in (0xF0, 0xF2, 0xF4, 0xF6, 0xF8, 0xFA, 0xFC):
    pat = bytes([lo, 0x07])
    i = 0
    out = []
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        if i >= 1 and d[i - 1] in OP:
            out.append((r.offset_to_addr(i - 1), OP[d[i - 1]]))
        i += 1
    print("$%04X: %2d  %s" % (0x0700 + lo, len(out),
                             ["$%06X %s" % (a, o) for a, o in out[:30]]))
