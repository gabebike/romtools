"""Desensambla el calculo de la componente lateral $01:B480..$B560 y busca
quien llama a $B4xx / $B35F (JSR/JSL) en el bank 01."""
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


disasm(0x81B480, 140, "APUNTADO LATERAL $81:B480..$B560")

print()
print("=" * 88)
print("BUSQUEDA DE LLAMADAS (JSR/JSL/JMP) A $B35F, $B480..$B560")
print("=" * 88)
objetivos = {0xB35F, 0xB50B, 0xB4DB, 0xB4C0, 0xB480}
for j in range(len(d) - 3):
    if d[j] not in (0x20, 0x22, 0x4C, 0x5C):
        continue
    tgt = d[j + 1] | (d[j + 2] << 8) | (d[j + 3] << 16)
    if tgt in objetivos:
        addr = r.offset_to_addr(j)
        print(f"  offset {j:06X}  ${addr >> 16:02X}:{addr & 0xFFFF:04X} -> "
              f"${tgt >> 16:02X}:{tgt & 0xFFFF:04X}")
