"""Busca llamadas/entradas a $01:B8AD y $01:B8EF, y el contexto de la decision
de buceo (estado 0x0E)."""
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


for pat in ('20 ef b8', '4c ef b8', '20 ad b8', '4c ad b8',
            '20 59 b9', '4c 59 b9', '20 f3 95', '4c f3 95'):
    bb = bytes.fromhex(pat)
    i = 0
    out = []
    while True:
        i = d.find(bb, i)
        if i < 0:
            break
        out.append(f"file {i:06X} ${addr_de_off(i):06X}")
        i += 1
    print(pat, out if out else "(ninguno)")


def disasm(addr, n, titulo):
    print()
    print("=" * 100)
    print(f"{titulo}   (${addr >> 16:02X}:{addr & 0xFFFF:04X})")
    print("=" * 100)
    ins = disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(addr), n)
    for i in ins:
        o = r.to_offset(i.addr)
        print(f"  {i.addr:06X}  {d[o:o + i.size].hex(' '):<12}  {i.text}")


disasm(0x019550, 0xC0, "$01:9550..$9610 (reaccion/entrada al buceo)")
