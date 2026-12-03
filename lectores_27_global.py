"""lectores_27_global.py - ¿Se leen P+$27..$2A en OTROS bancos (0x0B..0x0F)?
Patron LDA $0027,X (BD 27 00) en cualquier banco + contexto.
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

for k in (0x27, 0x28, 0x29, 0x2A, 0x0C, 0x0F, 0x10, 0x12, 0x14, 0x15, 0x16):
    pat = bytes([0xBD, k, 0x00])
    hits = []
    i = 0
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        hits.append(i)
        i += 1
    print(f"LDA ${k:02X},X (BD {k:02X} 00): {len(hits)} en TODA la ROM")
    for h in hits[:6]:
        a = r.offset_to_addr(h)
        ins = disasm_range(d, r.to_offset, r.offset_to_addr, h - 8, 9)
        print(f"    --- ${a:06X} (banco {h // 0x8000:02X}) ---")
        for x in ins:
            o2 = r.to_offset(x.addr)
            mark = '>>' if x.addr == a else '  '
            print(f"    {mark} {x.addr:06X}  {d[o2:o2+x.size].hex(' '):<14}  {x.text}")
