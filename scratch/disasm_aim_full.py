"""Desensambla el apuntado/lanzamiento completo $81:B1C0..$81:B540 y vuelca
las tablas $B207, $B247, $B277 y $B2A7 con sus valores reales."""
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
    print("=" * 100)
    print(f"{titulo}   (${addr >> 16:02X}:{addr & 0xFFFF:04X})")
    print("=" * 100)
    ins = disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(addr), n)
    for i in ins:
        o = r.to_offset(i.addr)
        print(f"  {i.addr:06X}  {d[o:o + i.size].hex(' '):<12}  {i.text}")


disasm(0x81B277, 240, "$81:B277..$B366 (tablas + inicio de $B35F)")

print()
print("=" * 100)
print("TABLA $81:B207 (posicion base por indice)")
print("=" * 100)
o = r.to_offset(0x81B207)
for i in range(16):
    w = d[o + 2 * i] | (d[o + 2 * i + 1] << 8)
    print(f"  [{i:02d}] 0x{w:04X} = {w}")

print()
print("=" * 100)
print("TABLA $81:B247 (24 palabras, desvio de la cruceta)")
print("=" * 100)
o = r.to_offset(0x81B247)
valores = []
for i in range(24):
    w = d[o + 2 * i] | (d[o + 2 * i + 1] << 8)
    if w & 0x8000:
        w -= 0x10000
    valores.append(w)
    print(f"  [{i:02d}] {w:+6d}")
print("  lista:", valores)

print()
print("=" * 100)
print("TABLA $81:B277 (24 palabras, factor de modulacion)")
print("=" * 100)
o = r.to_offset(0x81B277)
valores = []
for i in range(24):
    w = d[o + 2 * i] | (d[o + 2 * i + 1] << 8)
    valores.append(w)
    print(f"  [{i:02d}] 0x{w:04X} = {w}")
print("  lista:", valores)

print()
print("=" * 100)
print("TABLA $81:B2A7 (48 bytes, MODY por posicion Y)")
print("=" * 100)
o = r.to_offset(0x81B2A7)
valores = []
for i in range(48):
    b = d[o + i]
    valores.append(b)
    print(f"  [{i:02d}] 0x{b:02X} = {b}")
print("  lista:", valores)
