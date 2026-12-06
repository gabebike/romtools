"""Desensambla el despacho y lanzamiento de golpes en bank 81."""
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


# despacho de familia + desempaquetado de parametros
disasm(0x81B040, 80, "DESPACHO $81:B040 y tabla $B061")
disasm(0x81B0D0, 110, "CALCULO DEL INDICE / BASE $81:B0D0")
disasm(0x81B1D3, 120, "STEERING Y LANZAMIENTO $81:B1D3")
disasm(0x81B35F, 90, "DESEMPAQUETA PARAMS $81:B35F")
disasm(0x81B3A0, 90, "DESPUES DE PARAMS $81:B3A0")

print()
print("=" * 88)
print("TABLA DE SALTO $81:B061")
print("=" * 88)
o = r.to_offset(0x81B061)
for i in range(40):
    w = d[o + 2 * i] | (d[o + 2 * i + 1] << 8)
    print(f"  [{i:02d}] ${w:04X}")
