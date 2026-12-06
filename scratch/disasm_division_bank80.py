"""Tramo final de B35F y division hardware completa 80:8D0D + tiempo de vuelo B553."""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snes import SNESRom          # noqa: E402
from disasm import disasm_range   # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data


def disasm(addr, n, titulo):
    print()
    print("=" * 88)
    print(f"{titulo}   (${addr >> 16:02X}:{addr & 0xFFFF:04X})")
    print("=" * 88)
    ins = disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(addr), n)
    for i in ins:
        o = r.to_offset(i.addr)
        print(f"  {i.addr:06X}  {d[o:o+i.size].hex(' '):<12}  {i.text}")


disasm(0x81B466, 30, "FIN DE PARAMS: GRAVEDAD Y SALTO A APUNTADO")
disasm(0x808D0D, 70, "DIVISION HW COMPLETA $80:8D0D")
disasm(0x81B553, 110, "TIEMPO DE VUELO $81:B553")
