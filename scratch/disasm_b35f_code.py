"""Desensambla SOLO el codigo $81:B35F..$81:B563 (alineado al inicio real)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snes import SNESRom          # noqa: E402
from disasm import disasm_range   # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

NOTAS = {
    0x10B8: "$10B8,Y (entrada)",
    0x106E: "$106E,Y (direccion)",
    0x1088: "$1088,Y",
    0x108E: "$108E,Y",
    0x1094: "$1094,Y (flags)",
    0x10D0: "$10D0,Y (target X)",
    0x10D2: "$10D2,Y (target Y)",
    0x102B: "$102B,Y (x jugador)",
    0x102F: "$102F,Y (y jugador)",
    0x10AC: "$10AC,Y",
    0x10BC: "$10BC,Y",
    0x1422: "$1422 (Vy)",
    0x1426: "$1426 (Vz)",
    0x1428: "$1428",
    0x142A: "$142A",
    0x142B: "$142B (x pelota)",
    0x142F: "$142F (y pelota)",
    0x141E: "$141E (Vx)",
    0x141F: "$141F (signo Vx)",
    0x14B8: "$14B8 (id golpe)",
    0x14C2: "$14C2 (override)",
    0x0126: "$0126 (grav)",
    0x012A: "$012A (grav obj)",
    0x0030: "$30",
    0x0032: "$32",
    0x0034: "$34",
    0x0035: "$35",
    0x0036: "$36",
    0x0020: "$20",
    0x0050: "$50",
    0x0154: "$0154",
    0x0168: "$0168 (coef pista)",
}


def disasm(addr, n, titulo):
    print()
    print("=" * 110)
    print(f"{titulo}   (${addr >> 16:02X}:{addr & 0xFFFF:04X})")
    print("=" * 110)
    ins = disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(addr), n)
    for i in ins:
        o = r.to_offset(i.addr)
        nota = ""
        for var, txt in NOTAS.items():
            if f"${var:04X}" in i.text.upper():
                nota = "   ; " + txt
                break
        print(f"  {i.addr:06X}  {d[o:o + i.size].hex(' '):<12}  {i.text}{nota}")


disasm(0x81B35F, 0x204, "$81:B35F..$B563")
