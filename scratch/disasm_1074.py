"""Desensambla el escritor de $1074 y los handlers 12..34 de la tabla $B061."""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snes import SNESRom          # noqa: E402
from disasm import disasm_range   # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data


def disasm(addr, n, titulo):
    print()
    print("=" * 80)
    print(f"{titulo} (${addr >> 16:02X}:{addr & 0xFFFF:04X})")
    print("=" * 80)
    ins = disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(addr), n)
    for i in ins:
        o = r.to_offset(i.addr)
        print(f"  {i.addr:06X}  {d[o:o + i.size].hex(' '):<12}  {i.text}")


disasm(0x81A0B0, 40, "escritor $1074")
disasm(0x81B170, 80, "handlers $B170+ (12..34)")
disasm(0x81B1C0, 40, "segundo LDX $10B8")
