"""Busca accesos a $10D0 (target x) y contexto."""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snes import SNESRom          # noqa: E402
from disasm import disasm_range   # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

# patrones: STA $10D0,Y = 99 D0 10 ; STA $10D0,X = 9D D0 10 ; LDA $10D0,Y = B9 D0 10
pats = {
    'STA $10D0,Y': bytes([0x99, 0xD0, 0x10]),
    'STA $10D0,X': bytes([0x9D, 0xD0, 0x10]),
    'LDA $10D0,Y': bytes([0xB9, 0xD0, 0x10]),
    'LDA $10D0,X': bytes([0xBD, 0xD0, 0x10]),
    'STA $11D0,Y': bytes([0x99, 0xD0, 0x11]),
    'STA $11D0,X': bytes([0x9D, 0xD0, 0x11]),
}
for nom, pat in pats.items():
    hits = []
    i = 0
    while True:
        j = d.find(pat, i)
        if j < 0:
            break
        hits.append(j)
        i = j + 1
    print("=" * 88)
    print(f"{nom}: {len(hits)}")
    print("=" * 88)
    for j in hits[:8]:
        a = r.offset_to_addr(j)
        ins = disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(a - 16), 18)
        print(f"--- ${a >> 16:02X}:{a & 0xFFFF:04X} ---")
        for k in ins:
            o = r.to_offset(k.addr)
            marca = " <<<" if k.addr == a else ""
            print(f"  {k.addr:06X}  {d[o:o + k.size].hex(' '):<12}  {k.text}{marca}")
        print()
