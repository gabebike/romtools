"""
listar.py - Volcado legible de una o varias rutinas del ROM.
Uso:  python listar.py 2F72C [otra...]      (sin 0x inicial)
"""
from __future__ import annotations

import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, r'K:\Documents\Proyecto predeterminado\romtools')

from snes import SNESRom
from disasm import disasm_one

ROM = r'M:\win\Smash Tennis (Europe).sfc'


def listar(rom, raiz, max_ins=120):
    print('=' * 68)
    print(f'  ${raiz:06X}')
    print('=' * 68)
    off = rom.to_offset(raiz)
    m = x = 1
    for _ in range(max_ins):
        if off >= len(rom.data):
            break
        a = rom.offset_to_addr(off)
        ins = disasm_one(rom.data, off, a, m, x)
        if ins is None:
            break
        crudo = rom.data[off:off + ins.size].hex(' ').upper()
        marca = ''
        if ins.mnemo in ('STA', 'STX', 'STY', 'STZ'):
            marca = '   <<< ESCRIBE'
        elif ins.mnemo in ('LDA', 'LDX', 'LDY') and ins.mode in (
                'm', 'm,x', 'm,y', 'l'):
            marca = '   lee'
        elif ins.op in (0x20, 0x22):
            marca = '   >>> llama'
        print(f'  {ins.addr:06X}  {crudo:<9} {ins.text}{marca}')
        if ins.op in (0xC2, 0xE2):
            m = 1 if (ins.flags_after >> 5) & 1 else 0
            x = 1 if (ins.flags_after >> 4) & 1 else 0
        off += ins.size
        if ins.op in (0x60, 0x6B, 0x4C, 0x5C):
            break
        if (a & 0xFFFF) > 0xFF00:
            break
    print()


if __name__ == '__main__':
    rom = SNESRom(ROM)
    for arg in (sys.argv[1:] or ['2F72C']):
        listar(rom, int(arg.replace('$', ''), 16))
