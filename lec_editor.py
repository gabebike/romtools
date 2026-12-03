"""lec_editor.py - Desensambla las lecturas $0000,X/$0001,X/$0002,X en el
banco 02 (zona del editor $028D52 y $02E7xx) para ver si leen el nombre.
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


def bloque(addr: int, antes: int = 0x18, tam: int = 0x40) -> None:
    print()
    print("=" * 96)
    print(f"BLOQUE ${addr:06X}")
    print("=" * 96)
    o0 = r.to_offset(addr)
    prev = d[o0 - antes:o0]
    print(f"  bytes previos: {prev.hex(' ')}")
    # arranca EXACTAMENTE en la instruccion para no desalinear el barrido
    for x in disasm_range(d, r.to_offset, r.offset_to_addr, o0, tam):
        o2 = r.to_offset(x.addr)
        mark = '>>' if x.addr == addr else '  '
        print(f"  {mark} {x.addr:06X}  {d[o2:o2 + x.size].hex(' '):<14}  {x.text}")


for a in (0x0289DC, 0x0289E6, 0x028C08, 0x028C6E, 0x028C85, 0x028CD7):
    bloque(a)

for a in (0x02E73C, 0x02E74B, 0x02E756, 0x02E796, 0x02E7A1, 0x02E7BC, 0x02E7CE):
    bloque(a)
