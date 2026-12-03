"""menu_v.py - Contexto de la escritura STA $0110,Y en $02BC5E:
de donde sale A (indice de personaje -> slot V).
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


dump(0x02BC20, 0x50, "$02BC20..$02BC70 (previo a STA $0110,Y)")
dump(0x02EF50, 0x50, "$02EF50..$02EFA0 ($02EF73)")

# buscamos las otras escrituras a $0110
print()
print("=" * 84)
print("TODAS LAS ESCRITURAS A $0110")
print("=" * 84)
for pat, nom in ((b"\x99\x10\x01", "STA $0110,Y"),
                 (b"\x8d\x10\x01", "STA $0110"),
                 (b"\x9d\x10\x01", "STA $0110,X"),
                 (b"\x9f\x10\x01\x00", "STA $0110,X long")):
    i = 0
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        if i // 0x8000 in (0x00, 0x01, 0x02, 0x03):
            a = r.offset_to_addr(i)
            print(f"  {nom} en ${a:06X}")
        i += 1
