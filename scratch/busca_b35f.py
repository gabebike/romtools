"""Busca llamadas a $B35F y a $B046/$B061 y desensambla el entorno."""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snes import SNESRom          # noqa: E402
from disasm import disasm_range   # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

# Busca JSR/JSL/JMP a $B35F, $B046, $B061, $B553 en todo el ROM.
objetivos = {
    0xB35F: "B35F lanzamiento",
    0xB046: "B046 despacho",
    0xB061: "B061 tabla",
    0xB553: "B553 T",
    0xB492: "B492 JSR T",
}
for i in range(len(d) - 4):
    b = d[i]
    if b == 0x20:  # JSR abs
        tgt = d[i + 1] | (d[i + 2] << 8)
        if tgt in objetivos:
            a = r.offset_to_addr(i)
            print(f"JSR  {a:06X} -> {tgt:04X}  ({objetivos[tgt]})")
    elif b == 0x22:  # JSL long
        tgt = d[i + 1] | (d[i + 2] << 8) | (d[i + 3] << 16)
        if tgt in objetivos:
            a = r.offset_to_addr(i)
            print(f"JSL  {a:06X} -> {tgt:06X}  ({objetivos.get(tgt & 0xFFFF, '?')})")
    elif b == 0x4C:  # JMP abs
        tgt = d[i + 1] | (d[i + 2] << 8)
        if tgt in objetivos:
            a = r.offset_to_addr(i)
            print(f"JMP  {a:06X} -> {tgt:04X}  ({objetivos[tgt]})")


def disasm(addr, n, titulo):
    print()
    print("=" * 80)
    print(f"{titulo} (${addr >> 16:02X}:{addr & 0xFFFF:04X})")
    print("=" * 80)
    ins = disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(addr), n)
    for i in ins:
        o = r.to_offset(i.addr)
        print(f"  {i.addr:06X}  {d[o:o + i.size].hex(' '):<12}  {i.text}")


disasm(0x81B0E0, 60, "$B0E0 handlers 0..7")
disasm(0x81B100, 20, "$B100 handler 3")
