"""seg_desp39.py - Segundo sitio de despacho $01B9AE (JMP ($B061,X)):
contexto $01B9A0..$01B9C0 + caller de esa rutina.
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
out = Path(r"C:\Users\gab3\AppData\Local\Temp\seg_desp39.txt")

with out.open("w", encoding="utf-8") as f:
    f.write("=== $01B9A0..$01B9C0 ===\n")
    for i in disasm_range(d, r.to_offset, r.offset_to_addr,
                          r.to_offset(0x01B9A0), 30, m=1, x=1):
        o = r.to_offset(i.addr)
        bb = d[o:o + i.size]
        f.write("  %06X  %-12s  %s\n" % (i.addr, bb.hex(" "), i.text))
        if i.addr >= 0x01B9C0:
            break
    f.write("\n=== callers JSR/JMP $B9A0..$B9B0 (banco 01) ===\n")
    hits = []
    for i in range(len(d) - 3):
        if d[i] in (0x20, 0x4C) and d[i + 2] == 0xB9 and 0xA0 <= d[i + 1] <= 0xB0:
            addr = r.offset_to_addr(i)
            if 0x018000 <= addr <= 0x01FFFF:
                hits.append((addr, "JSR" if d[i] == 0x20 else "JMP",
                             d[i + 1] | 0xB900))
    for a, nom, dest in hits:
        f.write("  %s en $%06X -> $%04X\n" % (nom, a, dest))
    if not hits:
        f.write("  (ninguno directo)\n")

print("OK ->", out)
