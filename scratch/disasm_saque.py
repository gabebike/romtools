"""Desensambla los estados de saque $01:BB60..$BCAB y busca escritores de
$10D0/$10D2/$10AE/$10B0/$1094/$1098.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snes import SNESRom          # noqa: E402
from disasm import disasm_range   # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

RANGOS = [
    (0x01BB40, 0x01BCAB, "tabla de estados + saque"),
    (0x01B430, 0x01B4A0, "impacto saque"),
    (0x019218, 0x019260, "toss"),
]

out = Path(r"C:\Users\gab3\AppData\Local\Temp\saque_disasm.txt")
with out.open("w", encoding="utf-8") as f:
    for ini, fin, titulo in RANGOS:
        f.write("\n=== $%06X..$%06X  (%s) ===\n" % (ini, fin, titulo))
        for i in disasm_range(d, r.to_offset, r.offset_to_addr,
                              r.to_offset(ini), (fin - ini) * 2, m=1, x=1):
            if i.addr >= fin:
                break
            o = r.to_offset(i.addr)
            bb = d[o:o + i.size]
            marca = ""
            for var in ("$1094", "$1098", "$10AE", "$10B0", "$10D0", "$10D2",
                        "$106E", "$10B8", "$1002", "$1076"):
                if var in i.text:
                    marca = " <<"
                    break
            f.write("  %06X  %-14s  %s%s\n" % (i.addr, bb.hex(" "), i.text, marca))

print("OK ->", out)
