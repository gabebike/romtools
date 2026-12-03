"""cursor_a_v.py - Contexto de las escrituras de $0110 con LDA $14,X en
$02BC5E y $02EF73: como el indice de cursor 0..19 se convierte en V (0..25).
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

for addr, n, tag in ((0x02BC30, 0x60, "ESCRITURA $0110 en $02BC5E"),
                     (0x02EF50, 0x60, "ESCRITURA $0110 en $02EF73")):
    print()
    print("=" * 84)
    print(tag)
    print("=" * 84)
    ins = disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(addr), n)
    for x in ins:
        o = r.to_offset(x.addr)
        print(f"  {x.addr:06X}  {d[o:o+x.size].hex(' '):<14}  {x.text}")

# busqueda de la tabla que traduce cursor -> V: LDA $xxxx,X seguido de STA $0110
print()
print("=" * 84)
print("LDA abs,X que precede a STA $0110 (99 10 01)")
print("=" * 84)
pat = b"\x99\x10\x01"
i = 0
while True:
    i = d.find(pat, i)
    if i < 0:
        break
    if i // 0x8000 in (0x02,):
        a = r.offset_to_addr(i)
        ins = disasm_range(d, r.to_offset, r.offset_to_addr, i - 12, 15)
        print(f"  --- ${a:06X} ---")
        for x in ins:
            o2 = r.to_offset(x.addr)
            mark = '>>' if x.addr == a else '  '
            print(f"  {mark} {x.addr:06X}  {d[o2:o2+x.size].hex(' '):<14}  {x.text}")
    i += 1
