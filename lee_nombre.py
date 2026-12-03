"""lee_nombre.py - Busca LDA $0000,X / LDA $0002,X ... (BD 00 00, BD 02 00)
en bancos de codigo: lecturas del nombre con X=P. Muestra contexto.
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
CODE = (0x00, 0x01, 0x02, 0x03, 0x06, 0x07, 0x08, 0x09, 0x0A, 0x0B,
        0x0C, 0x0D, 0x0E, 0x0F)

for k in (0x00, 0x02, 0x04, 0x06):
    pat = bytes([0xBD, k, 0x00])
    hits = []
    i = 0
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        if i // 0x8000 in CODE:
            hits.append(i)
        i += 1
    print(f"\n{'='*84}\nLDA ${k:02X},X (BD {k:02X} 00): {len(hits)} hits en bancos de codigo\n{'='*84}")
    for h in hits[:12]:
        a = r.offset_to_addr(h)
        ins = disasm_range(d, r.to_offset, r.offset_to_addr, h - 10, 14)
        print(f"    --- ${a:06X} ---")
        for x in ins:
            o2 = r.to_offset(x.addr)
            mark = '>>' if x.addr == a else '  '
            print(f"    {mark} {x.addr:06X}  {d[o2:o2+x.size].hex(' '):<14}  {x.text}")
