"""Busca quien pone el estado de jugador $1002 = 0x0E (buceo) y quien
inicializa $1076 antes de entrar. Escanea patrones de store inmediato.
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


def addr_de_off(off):
    # LoROM: file = ((bank & 0x7F) << 15) | (addr & 0x7FFF)
    banco = off >> 15
    return 0x8000 + (off & 0x7FFF) + (banco << 16)


def busca(pat, titulo, maximo=40):
    bb = bytes.fromhex(pat)
    print()
    print(f"== {pat}  ({titulo})")
    i = 0
    n = 0
    while n < maximo:
        i = d.find(bb, i)
        if i < 0:
            break
        print(f"  file {i:06X}  ${addr_de_off(i):06X}")
        i += 1
        n += 1
    if n == 0:
        print("  (ninguno)")


busca('a9 0e 00', "LDA #$000E")
busca('a9 0e 00 99 02 10', "LDA #$000E / STA $1002,Y")
busca('a9 0e 00 9f 02 10 7e', "LDA #$000E / STA $7E1002,X")
busca('a9 0e 00 9d 02 10', "LDA #$000E / STA $1002,X")
busca('22 04 a7 01', "JSL $01A704")
busca('20 04 a7', "JSR $01A704")
busca('4c 04 a7', "JMP $01A704")
