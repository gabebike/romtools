"""Desensambla $01:B439..$B553 (impacto completo) y $01:B553..$B61C."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snes import SNESRom          # noqa: E402
from disasm import disasm_range   # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
out = Path(r"C:\Users\gab3\AppData\Local\Temp\b439_disasm.txt")

with out.open("w", encoding="utf-8") as f:
    for ini, fin, titulo in [
        (0x01B439, 0x01B553, "impacto B439..B553"),
        (0x01B553, 0x01B61C, "B553..B61C"),
    ]:
        f.write("\n=== $%06X..$%06X  (%s) ===\n" % (ini, fin, titulo))
        for i in disasm_range(d, r.to_offset, r.offset_to_addr,
                              r.to_offset(ini), (fin - ini) * 2, m=1, x=1):
            if i.addr >= fin:
                break
            o = r.to_offset(i.addr)
            bb = d[o:o + i.size]
            f.write("  %06X  %-14s  %s\n" % (i.addr, bb.hex(" "), i.text))

print("OK ->", out)
