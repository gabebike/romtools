"""vmadd_2116.py - Quien escribe $2116/$2117 (VMADD) y de donde sale el
valor: ¿$07F0?  Para §39 (rutina nombre $018D4A).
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

# localiza STA $2116 y mira 6 instrucciones antes
pats = [b"\x8d\x16\x21", b"\x8d\x17\x21"]
vistos = []
for pat in pats:
    i = 0
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        vistos.append(r.offset_to_addr(i))
        i += 1

for a in sorted(set(vistos))[:20]:
    print("--- STA $2116/$2117 en $%06X ---" % a)
    ini = max(0, r.to_offset(a) - 16)
    for x in disasm_range(d, r.to_offset, r.offset_to_addr, ini, 8, m=1, x=1):
        o = r.to_offset(x.addr)
        b = d[o:o + x.size]
        print("    %06X  %-12s  %s" % (x.addr, b.hex(" "), x.text))
        if x.addr >= a:
            break
    print()
