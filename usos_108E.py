"""usos_108E.py - ¿Que es $108E,Y? Escrituras/lecturas y contexto.
Tambien $1076,Y (destino del lector) y $1088/$108A.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom          # noqa: E402
from disasm import disasm_range   # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

for pat, nom in ((b"\x99\x8e\x10", "STA $108E,Y"),
                 (b"\xb9\x8e\x10", "LDA $108E,Y")):
    hits = []
    i = 0
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        if i // 0x8000 in (0x00, 0x01, 0x02, 0x03, 0x06, 0x07, 0x08, 0x09):
            hits.append(i)
        i += 1
    print(f"\n{'='*84}\n{nom}: {len(hits)} hits\n{'='*84}")
    for h in hits[:14]:
        a = r.offset_to_addr(h)
        ins = disasm_range(d, r.to_offset, r.offset_to_addr, h - 8, 11)
        print(f"    --- ${a:06X} ---")
        for x in ins:
            o2 = r.to_offset(x.addr)
            mark = '>>' if x.addr == a else '  '
            print(f"    {mark} {x.addr:06X}  {d[o2:o2+x.size].hex(' '):<14}  {x.text}")
