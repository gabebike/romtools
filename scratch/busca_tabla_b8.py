"""Busca punteros de tabla a $B8AD/$B8EF/$B8xx y vuelca $01:B040..$B0A0."""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snes import SNESRom          # noqa: E402
from disasm import disasm_range   # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data


def addr_de_off(off):
    banco = off >> 15
    return 0x8000 + (off & 0x7FFF) + (banco << 16)


for pat in ('ef b8', 'ad b8', 'f3 95', '2f 9b'):
    bb = bytes.fromhex(pat)
    i = 0
    out = []
    while True:
        i = d.find(bb, i)
        if i < 0:
            break
        out.append(f"{i:06X}/${addr_de_off(i):06X}")
        i += 1
    print(pat, out[:40])


def palabras(addr, n, titulo):
    print()
    print("=" * 100)
    print(titulo)
    print("=" * 100)
    o = r.to_offset(addr)
    for i in range(n):
        w = d[o + 2 * i] | (d[o + 2 * i + 1] << 8)
        print(f"  [{i:02X}] ${w:04X}")


def disasm(addr, n, titulo):
    print()
    print("=" * 100)
    print(f"{titulo}   (${addr >> 16:02X}:{addr & 0xFFFF:04X})")
    print("=" * 100)
    ins = disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(addr), n)
    for i in ins:
        o = r.to_offset(i.addr)
        print(f"  {i.addr:06X}  {d[o:o + i.size].hex(' '):<12}  {i.text}")


palabras(0x01B040, 0x30, "tabla $01:B040 (48 palabras)")
disasm(0x01B8D0, 0x90, "$01:B8D0..$B960")
