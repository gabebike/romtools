"""Desensambla el bloque de apuntado/lanzamiento $81:B1C0..$81:B553 completo,
con anotaciones de las variables de WRAM, y busca quien escribe $10B8/$1094.
"""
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
    0x10B8: "$10B8,Y (entrada/indice de golpe)",
    0x106E: "$106E,Y (direccion)",
    0x1088: "$1088,Y",
    0x108E: "$108E,Y",
    0x1094: "$1094,Y (flags de entrada)",
    0x10D0: "$10D0,Y (target X)",
    0x10D2: "$10D2,Y (target Y)",
    0x102B: "$102B,Y (x jugador)",
    0x102F: "$102F,Y (y jugador)",
    0x10AC: "$10AC,Y (timer?)",
    0x10BC: "$10BC,Y",
    0x1422: "$1422 (Vy pelota)",
    0x1426: "$1426 (Vz pelota)",
    0x1428: "$1428",
    0x142A: "$142A",
    0x142B: "$142B (x pelota)",
    0x142F: "$142F (y pelota)",
    0x141E: "$141E (Vx pelota)",
    0x141F: "$141F (signo Vx)",
    0x14B8: "$14B8 (id de golpe)",
    0x14C2: "$14C2 (override)",
    0x0126: "$0126 (gravedad activa)",
    0x012A: "$012A (gravedad objetivo)",
    0x0030: "$30",
    0x0032: "$32",
    0x0034: "$34",
    0x0035: "$35",
    0x0036: "$36",
    0x0020: "$20",
    0x0050: "$50",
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
            # buscar el literal hex de la variable en el texto
            if f"${var:04X}" in i.text.upper():
                nota = "   ; " + txt
                break
        print(f"  {i.addr:06X}  {d[o:o + i.size].hex(' '):<12}  {i.text}{nota}")


disasm(0x81B1C0, 0x3A3, "$81:B1C0..$B563")


def buscar(patron: bytes, etiqueta: str, maximo: int = 40):
    print()
    print("=" * 110)
    print(f"{etiqueta}: patron {patron.hex(' ')}")
    print("=" * 110)
    n = 0
    for i in range(len(d) - len(patron)):
        if d[i:i + len(patron)] == patron:
            addr = r.offset_to_addr(i)
            if addr is None:
                continue
            print(f"  file 0x{i:06X}  ${addr:06X}")
            n += 1
            if n >= maximo:
                break
    if not n:
        print("  (ninguno)")


buscar(bytes.fromhex("99 b8 10"), "STA $10B8,Y")
buscar(bytes.fromhex("9d b8 10"), "STA $10B8,X")
buscar(bytes.fromhex("8d b8 10"), "STA $10B8")
buscar(bytes.fromhex("b9 b8 10"), "LDA $10B8,Y")
buscar(bytes.fromhex("99 94 10"), "STA $1094,Y")
buscar(bytes.fromhex("9d 94 10"), "STA $1094,X")
buscar(bytes.fromhex("8d 94 10"), "STA $1094")
