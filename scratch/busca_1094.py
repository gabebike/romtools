"""Busca escritores/lectores de $1094, $1098, $106E y el decodificador de mando."""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

d = Path(r"R:\win\Smash Tennis (Europe).sfc").read_bytes()


def addr_de_off(off: int) -> int:
    banco = off >> 15
    return 0x8000 + (off & 0x7FFF) + (banco << 16)


def buscar(pat: bytes, etiqueta: str, maximo: int = 40):
    print(f"== {etiqueta}: {pat.hex(' ')}")
    i = 0
    n = 0
    while n < maximo:
        i = d.find(pat, i)
        if i < 0:
            break
        print(f"  {i:06X} ${addr_de_off(i):06X}  {d[max(0, i - 8):i + 10].hex(' ')}")
        i += 1
        n += 1
    print()


# stores a $1094/$1098 (indexados por Y: 99 94 10 / 9D 94 10; absolutos 8D 94 10)
for off, nombre in ((0x1094, '1094'), (0x1098, '1098'), (0x106E, '106E'),
                    (0x10B8, '10B8')):
    for op, opn in ((0x99, 'STA abs,Y'), (0x9D, 'STA abs,X'), (0x8D, 'STA abs'),
                    (0x9F, 'STA long,X')):
        if op in (0x9F,):
            pat = bytes([op]) + off.to_bytes(2, 'little') + b'\x00'
        else:
            pat = bytes([op]) + off.to_bytes(2, 'little')
        buscar(pat, f"{opn} ${nombre}")
