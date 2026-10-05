"""
dispatch.py - La tabla de 24 punteros en $018D85: leerla y desensamblar
la rutina que la consume. Ese es el dispatcher de golpes del juego.

Ademas: $02BF9B y $02F174 referencian $8DF5 = SENSYU BACK-A, el indice 2.
Son dos consumidores reales.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom  # noqa: E402
from disasm import disasm_range  # noqa: E402

r = SNESRom(r"M:\win\Smash Tennis (Europe).sfc")
d = r.data

NAMES = (['SENSYU FORE-A', 'SENSYU FORE-B', 'SENSYU BACK-A', 'SENSYU BACK-B',
          'KYOUTUU FORE-A', 'KYOUTUU FORE-B', 'KYOUTUU BACK-A', 'KYOUTUU BACK-B',
          'VOLLEY(L) FORE-A', 'VOLLEY(L) FORE-B', 'VOLLEY(L) BACK-A',
          'VOLLEY(L) BACK-B', 'L-VOLLEY FORE-A', 'L-VOLLEY FORE-B',
          'L-VOLLEY BACK-A', 'L-VOLLEY BACK-B', 'H-VOLLEY FORE-A',
          'H-VOLLEY FORE-B', 'H-VOLLEY BACK-A', 'H-VOLLEY BACK-B',
          'SMASH A', 'SMASH B', 'SERVICE A', 'SERVICE B'])

print("=" * 84)
print("1) TABLA DE 24 PUNTEROS EN $018D85")
print("=" * 84)
B = r.to_offset(0x018D85)
for i in range(24):
    v = d[B + i * 2] | (d[B + i * 2 + 1] << 8)
    print(f"  {i:2d}  ${v:04X}  ->  {NAMES[i]}")

print()
print("=" * 84)
print("2) CODIGO INMEDIATAMENTE ANTES (el que la construye y la consume)")
print("=" * 84)
ins = disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(0x018D00), 70)
for i in ins:
    o = r.to_offset(i.addr)
    print(f"  {i.addr:06X}  {d[o:o+i.size].hex(' '):<9}  {i.text}")

print()
print("=" * 84)
print("3) CONSUMIDOR $02BF9B (usa SENSYU BACK-A, indice 2)")
print("=" * 84)
ins = disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(0x02BF40), 55)
for i in ins:
    o = r.to_offset(i.addr)
    print(f"  {i.addr:06X}  {d[o:o+i.size].hex(' '):<9}  {i.text}")

print()
print("=" * 84)
print("4) CONSUMIDOR $02F174 (usa SENSYU BACK-A, indice 2)")
print("=" * 84)
ins = disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(0x02F100), 55)
for i in ins:
    o = r.to_offset(i.addr)
    print(f"  {i.addr:06X}  {d[o:o+i.size].hex(' '):<9}  {i.text}")