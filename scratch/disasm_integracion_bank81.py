"""Desensambla la integracion de la pelota $81:920E..$9330 para ver como
$141E/$1422/$1426 pasan a posicion (px/frame reales)."""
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


disasm(0x81920E, 140, "PIPELINE DE FISICA $81:920E..")
disasm(0x81922D, 120, "INTEGRACION X/Y/Z $81:922D")
disasm(0x81925E, 100, "ESCALADO POR PROFUNDIDAD $81:925E")
disasm(0x8192B0, 90, "DESPUES DEL ESCALADO $81:92B0")
disasm(0x81932C, 80, "RED / LIMITES $81:932C")
