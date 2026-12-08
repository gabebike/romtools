"""Contexto de las tablas de estado de jugador: $01:A000-$A0E0 y $01:BB00-$BB80."""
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


def palabras(addr, n, titulo):
    print()
    print("=" * 100)
    print(titulo)
    print("=" * 100)
    o = r.to_offset(addr)
    for i in range(n):
        w = d[o + 2 * i] | (d[o + 2 * i + 1] << 8)
        print(f"  [{i:02X}] ${w:04X}")


disasm(0x01A000, 0xE0, "$01:A000..$A0E0")
disasm(0x01BB00, 0x80, "$01:BB00..$BB80")
palabras(0x01A0A0, 0x20, "tabla $01:A0A0 (20 palabras)")
palabras(0x01BB40, 0x20, "tabla $01:BB40 (20 palabras)")
