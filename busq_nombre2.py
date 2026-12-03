"""busq_nombre2.py - Busca el lector del nombre:
  a) LDX/LDY $1074,Y (BE/BC 74 10) seguido en 40 bytes de BD/B9 xx 00 (xx<0x40)
  b) LDA $7E0000,X con X=P (los 3 hits) - contexto completo
Devuelve candidatos.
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

print("=" * 84)
print("a) LDX/LDY $1074,Y seguido de lectura indexada de offset bajo")
print("=" * 84)
for pat, nm in ((b"\xbe\x74\x10", "LDX $1074,Y"), (b"\xbc\x74\x10", "LDY $1074,Y")):
    i = 0
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        if i // 0x8000 in CODE:
            win = d[i:i + 44]
            rd = [(j, win[j + 1]) for j in range(len(win) - 2)
                  if win[j] in (0xBD, 0xB9, 0xB5) and win[j + 1] < 0x40
                  and (win[j] != 0xB5 or True)]
            if rd:
                a = r.offset_to_addr(i)
                print(f"\n  --- ${a:06X} {nm} --- lecturas: "
                      f"{[(f'${o:02X}') for _, o in rd]}")
                ins = disasm_range(d, r.to_offset, r.offset_to_addr, i - 4, 22)
                for x in ins:
                    o2 = r.to_offset(x.addr)
                    mark = '>>' if x.addr == a else '  '
                    print(f"  {mark} {x.addr:06X}  {d[o2:o2+x.size].hex(' '):<14}  {x.text}")
        i += 1

print()
print("=" * 84)
print("b) Los 3 hits de LDA $7E0000,X (BF 00 00 7E) en bancos de codigo")
print("=" * 84)
i = 0
while True:
    i = d.find(b"\xbf\x00\x00\x7e", i)
    if i < 0:
        break
    if i // 0x8000 in CODE:
        a = r.offset_to_addr(i)
        ins = disasm_range(d, r.to_offset, r.offset_to_addr, i - 8, 16)
        print(f"\n  --- ${a:06X} ---")
        for x in ins:
            o2 = r.to_offset(x.addr)
            mark = '>>' if x.addr == a else '  '
            print(f"  {mark} {x.addr:06X}  {d[o2:o2+x.size].hex(' '):<14}  {x.text}")
    i += 1
