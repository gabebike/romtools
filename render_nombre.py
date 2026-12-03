"""render_nombre.py - Busca 'LDX $1074,Y' (BE 74 10) seguido de lecturas
BD 00 00 / BD 02 00 ... con X=P: ese es el renderer del nombre.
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

pat = b"\xbe\x74\x10"
i = 0
while True:
    i = d.find(pat, i)
    if i < 0:
        break
    if i // 0x8000 in (0x00, 0x01, 0x02, 0x03, 0x06, 0x07, 0x08, 0x09, 0x0A):
        # ¿hay un BD xx 00 en los 40 bytes siguientes?
        win = d[i:i + 48]
        reads = [j for j in range(len(win) - 2)
                 if win[j] == 0xBD and win[j + 2] == 0x00 and win[j + 1] < 0x40]
        a = r.offset_to_addr(i)
        print(f"\n{'='*84}\nLDX $1074,Y en ${a:06X} - lecturas BD xx 00 siguientes: "
              f"{[f'${x:02X}' for x in (win[j+1] for j in reads)]}\n{'='*84}")
        ins = disasm_range(d, r.to_offset, r.offset_to_addr, i - 6, 26)
        for x in ins:
            o2 = r.to_offset(x.addr)
            mark = '>>' if x.addr == a else '  '
            print(f"  {mark} {x.addr:06X}  {d[o2:o2+x.size].hex(' '):<14}  {x.text}")
    i += 1
