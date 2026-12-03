"""nmi_crudo.py - Bytes crudos del NMI $00:8276 + desensamblaje forzado
con varios flags. Para §39.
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

off = 0x8276 & 0x7FFF   # banco 00
print("bytes $00:8276.. (file 0x%04X):" % off)
print(d[off:off + 96].hex(" "))
print()

for (m, x) in ((1, 1), (0, 0), (1, 0), (0, 1)):
    print("--- m=%d x=%d ---" % (m, x))
    try:
        for i in disasm_range(d, r.to_offset, r.offset_to_addr, off, 40, m=m, x=x):
            o = i.addr & 0x7FFF if (i.addr >> 16) == 0 else None
            b = d[r.to_offset(i.addr):r.to_offset(i.addr) + i.size]
            print("  %06X  %-12s  %s" % (i.addr, b.hex(" "), i.text))
    except Exception as e:
        print("  EXC:", e)
    print()
