"""lectores_27_long.py - Busca lecturas LONG del registro ($7E0027..$7E002A)
y de offsets vecinos ($7E0000+dir) en TODA la ROM.
Patrones: BF k 00 7E (LDA long,X) y B5 k /95 k (zp) y BD k 00 ya descartados.
Ademas STA/LDA directo de $7E0027 (AF/8F 27 00 7E).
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

pats = []
for k in (0x27, 0x28, 0x29, 0x2A):
    pats.append((f"BF {k:02X} 00 7E  LDA ${k:02X},X long", bytes([0xBF, k, 0x00, 0x7E])))
    pats.append((f"B9 {k:02X} 00     LDA ${k:02X},Y abs", bytes([0xB9, k, 0x00])))
    pats.append((f"B5 {k:02X}        LDA ${k:02X} zp", bytes([0xB5, k])))
for nom, pat in pats:
    hits = []
    i = 0
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        hits.append(i)
        i += 1
    print(f"{nom}: {len(hits)} en TODA la ROM")
    for h in hits[:6]:
        a = r.offset_to_addr(h)
        ins = disasm_range(d, r.to_offset, r.offset_to_addr, h - 8, 9)
        print(f"    --- ${a:06X} (banco {h // 0x8000:02X}) ---")
        for x in ins:
            o2 = r.to_offset(x.addr)
            mark = '>>' if x.addr == a else '  '
            print(f"    {mark} {x.addr:06X}  {d[o2:o2+x.size].hex(' '):<14}  {x.text}")
