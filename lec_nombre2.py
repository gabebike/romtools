"""lec_nombre2.py - Busca lectores de los bytes $00..$07 del registro con
X=P (LDA $00nn,X / LDA $00nn,Y) en TODOS los bancos y desensambla los
contextos interesantes para localizar el render del nombre.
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

hits = {nn: [] for nn in range(8)}
i = 0
while True:
    i = d.find(b"\xbd", i)
    if i < 0:
        break
    if i + 3 <= len(d) and d[i + 1] < 8 and d[i + 2] == 0x00:
        hits[d[i + 1]].append(("X", i))
    i += 1
i = 0
while True:
    i = d.find(b"\xb9", i)
    if i < 0:
        break
    if i + 3 <= len(d) and d[i + 1] < 8 and d[i + 2] == 0x00:
        hits[d[i + 1]].append(("Y", i))
    i += 1

for nn in range(8):
    lst = hits[nn]
    print(f"LDA $00{nn:02X},{{X|Y}}: {len(lst)} hits")
    for reg, off in lst:
        print(f"    {reg} ${r.offset_to_addr(off):06X}")


def bloque(addr: int, antes: int = 0x20, tam: int = 0x50) -> None:
    print()
    print("=" * 96)
    print(f"BLOQUE ${addr:06X}")
    print("=" * 96)
    o0 = r.to_offset(addr)
    print(f"  bytes previos: {d[o0 - antes:o0].hex(' ')}")
    for x in disasm_range(d, r.to_offset, r.offset_to_addr, o0, tam):
        o2 = r.to_offset(x.addr)
        mark = '>>' if x.addr == addr else '  '
        print(f"  {mark} {x.addr:06X}  {d[o2:o2 + x.size].hex(' '):<14}  {x.text}")


for a in (0x02B5A1, 0x02D572, 0x038324, 0x028C85, 0x02E756, 0x028C6E):
    bloque(a)
