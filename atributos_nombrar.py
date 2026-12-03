"""atributos_nombrar.py - Para CADA copia en WRAM del init, encuentra TODOS
los lectores (cualquier opcode, no solo LDA) y desensambla contexto, para
poder nombrar el atributo que representa.

Copias hechas por $01:A0D8..$A1AF (init de personaje):
    $100C <- P+$0A   $10B6 <- P+$0B   $101E <- (P+$0D)<<4  $1022 <- (P+$0E)<<4
    $1078 <- (P+$2B)*4 ... $1084 <- (P+$31)   $10A2..$10AA <- P+$32..$36
    $1010/$1012 <- tabla $81A22F[(P+$09)]  $1016 <- P+$08
Busqueda: en bancos de codigo, cualquier instruccion cuyo OPERANDO de 16 bit
sea la direccion ($xx 10 little endian). 2 bytes basta: [low, 0x10].
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom          # noqa: E402
from disasm import disasm_range   # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
CODE_BANKS = {0x00, 0x01, 0x02, 0x03, 0x06, 0x07, 0x08, 0x09, 0x0A, 0x0B}


def off(a):
    return r.to_offset(a)


CAMPOS = [
    (0x100C, "P+$0A", "flag 0/1"),
    (0x10B6, "P+$0B", "0/1"),
    (0x101E, "(P+$0D)<<4", "pos X home?"),
    (0x1022, "(P+$0E)<<4", "pos Y home?"),
    (0x1078, "(P+$2B)*4", "offset familia 1"),
    (0x107A, "(P+$2C)*4", "offset familia 2"),
    (0x107C, "(P+$2D)*4", "offset familia 3"),
    (0x107E, "(P+$2E)*4", "offset familia 4"),
    (0x1080, "(P+$2F)*4", "offset familia 5"),
    (0x1082, "P+$30", "flag 0/1"),
    (0x1084, "P+$31", "flag 0/1"),
    (0x10A2, "P+$32", "umbral"),
    (0x10A4, "P+$36", "umbral+0x20"),
    (0x10A6, "P+$34", "umbral?"),
    (0x10A8, "P+$35", "umbral?"),
    (0x10AA, "P+$33", "?"),
    (0x1016, "P+$08 (idx)", "indice grafico"),
    # tambien: $1074 = P base (ya estudiado), y $1070 = char id
    (0x10D8, "copia de $101E", "pos X temporaral"),
]

for addr, origen, nota in CAMPOS:
    lo = addr & 0xFF
    print()
    print("=" * 84)
    print(f"${addr:04X}  ({origen}; {nota})")
    print("=" * 84)
    hits = []
    i = 0
    pat = bytes([lo, 0x10])
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        if i // 0x8000 in CODE_BANKS and i >= 2:
            # el byte anterior debe ser un opcode razonable (no datos)
            op = d[i - 1]
            if op in (0x19, 0x39, 0x59, 0x79, 0xB9, 0xD9, 0xF9,   # ADC/SBC/CMP abs,Y
                      0x1D, 0x3D, 0x5D, 0x7D, 0xBD, 0xDD, 0xFD,   # abs,X
                      0x99, 0x9D,                                   # STA
                      0x2C, 0x2D, 0x2E, 0x3C,                      # BIT/AND
                      0x89, 0x09, 0x49, 0x69, 0xA9, 0xC9, 0xE9,
                      0x0C, 0x1C, 0x3C, 0x5C, 0x7C, 0xDC, 0xFC,
                      0x20, 0x22, 0x4C, 0x6C, 0x7C, 0x80, 0x90,
                      0xB0, 0xD0, 0xF0, 0x10, 0x30, 0x50, 0x70):
                hits.append(i - 1)
        i += 1
    # dedup y limita
    seen = set()
    uniq = []
    for h in hits:
        if h not in seen:
            seen.add(h)
            uniq.append(h)
    print(f"  {len(uniq)} referencias")
    for h in uniq[:14]:
        a = r.offset_to_addr(h)
        ins = disasm_range(d, r.to_offset, r.offset_to_addr, h - 5, 9)
        print(f"    --- ${a:06X} ---")
        for x in ins:
            o2 = off(x.addr)
            mark = '>>' if x.addr == a else '  '
            print(f"    {mark} {x.addr:06X}  {d[o2:o2+x.size].hex(' '):<14}  {x.text}")
