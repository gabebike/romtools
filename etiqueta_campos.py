"""etiqueta_campos.py - Contexto de los lectores para etiquetar campos:
  P+$0A -> $100C (leido en $018720)
  P+$0B -> $10B6 (leido en $01C0FC, +/-7)
  P+$0D/$0E -> $101E/$1022 (sumados en $01A9AB)
  $1082 (P+$30), $1084 (P+$31), $1088 (indice de golpe 30)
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


def dump(addr, n, tag):
    print()
    print("=" * 84)
    print(tag)
    print("=" * 84)
    ins = disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(addr), n)
    for x in ins:
        o = r.to_offset(x.addr)
        print(f"  {x.addr:06X}  {d[o:o+x.size].hex(' '):<14}  {x.text}")


dump(0x0186F0, 0x50, "USO DE $100C,Y (P+$0A) - $0186F0..$018740")
dump(0x01C0D0, 0x60, "USO DE $10B6,Y (P+$0B) - $01C0D0..$01C130")
dump(0x01A990, 0x50, "USO DE $101E/$1022 (P+$0D/$0E * 16) - $01A990")

print()
print("=" * 84)
print("LECTORES/ESCRITORES DE $1082 (P+$30), $1084 (P+$31), $1088")
print("=" * 84)
for pat, nom in ((b"\xb9\x82\x10", "LDA $1082,Y"),
                 (b"\x99\x82\x10", "STA $1082,Y"),
                 (b"\xb9\x84\x10", "LDA $1084,Y"),
                 (b"\x99\x84\x10", "STA $1084,Y"),
                 (b"\xb9\x88\x10", "LDA $1088,Y"),
                 (b"\x99\x88\x10", "STA $1088,Y"),
                 (b"\xb9\x86\x10", "LDA $1086,Y")):
    hits = []
    i = 0
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        if i // 0x8000 in (0x00, 0x01, 0x02, 0x03, 0x06, 0x07, 0x08, 0x09):
            hits.append(i)
        i += 1
    print(f"\n  {nom}: {len(hits)}")
    for h in hits[:8]:
        a = r.offset_to_addr(h)
        ins = disasm_range(d, r.to_offset, r.offset_to_addr, h - 6, 8)
        print(f"    --- ${a:06X} ---")
        for x in ins:
            o2 = r.to_offset(x.addr)
            mark = '>>' if x.addr == a else '  '
            print(f"    {mark} {x.addr:06X}  {d[o2:o2+x.size].hex(' '):<14}  {x.text}")
