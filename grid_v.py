"""grid_v.py - Quien escribe $14,X (el indice de personaje que el menu
pone en $0110,Y).  Busca STA $14,X y su tabla origen.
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


def show(h, antes=8, n=10):
    a = r.offset_to_addr(h)
    ins = disasm_range(d, r.to_offset, r.offset_to_addr, h - antes, n)
    print(f"    --- ${a:06X} (banco {h // 0x8000:02X}) ---")
    for x in ins:
        o2 = r.to_offset(x.addr)
        mark = '>>' if x.addr == a else '  '
        print(f"    {mark} {x.addr:06X}  {d[o2:o2+x.size].hex(' '):<14}  {x.text}")


for pat, nom in ((b"\x95\x14", "STA $14,X"),
                 (b"\x85\x14", "STA $14"),
                 (b"\x94\x14", "STX $14,Y")):
    hits = []
    i = 0
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        if i // 0x8000 in (0x00, 0x01, 0x02, 0x03, 0x06, 0x07, 0x08):
            hits.append(i)
        i += 1
    print(f"{nom}: {len(hits)}")
    for h in hits[:14]:
        show(h)
