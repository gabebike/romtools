"""despacho_familias.py - Desensambla LIMPIO el despacho $01:B040..$B1C0
para mapear: rutina idx -> (base $86xx + offset por personaje $1078..$1084).
Esto es la variacion de golpes POR PERSONAJE: cada familia de golpe toma
4 bytes de $8601..$86B0 desplazados por un offset propio del registro.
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


def off(a):
    return r.to_offset(a)


ins = disasm_range(d, r.to_offset, r.offset_to_addr, off(0x01B040), 0x180)
print("=" * 84)
print("DESPACHO $01:B040..B1C0  (JMP ($B061,X) en $B046)")
print("=" * 84)
for i in ins:
    o = off(i.addr)
    print(f"  {i.addr:06X}  {d[o:o+i.size].hex(' '):<14}  {i.text}")

# y la tabla de saltos $01:B061: 32 entradas de 16 bits (banco 01)
print()
print("=" * 84)
print("TABLA $01:B061 (32 entradas -> rutina)")
print("=" * 84)
o = off(0x01B061)
for k in range(32):
    v = d[o + 2 * k] | (d[o + 2 * k + 1] << 8)
    print(f"  [{k:2d}] = ${v:04X}")
