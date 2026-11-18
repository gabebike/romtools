"""
refs2.py - Referencias a direcciones WRAM concretas en todo el ROM.

A diferencia de refs.py (que buscan punteros 16 bits), esto valida el
opcode: recorre el ROM desensamblando y recoge SOLO instrucciones cuyo
operando absoluto sea la direccion buscada. Filtra los falsos positivos
que daria una busqueda byte a byte.

Uso:  python refs2.py 1D90 1DA0      (rango 16 bits, en hexadecimal)
"""
from __future__ import annotations

import sys
from collections import defaultdict

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, r'R:\Documents\Proyecto predeterminado\romtools')

from snes import SNESRom
from disasm import disasm_one, O, LEN

ROM = r'R:\win\Smash Tennis (Europe).sfc'
MODOS_ABS16 = {'m', 'm,x', 'm,y'}        # operando de 2 bytes (banco 0)
MODOS_ABS24 = {'l', 'l,x', 'l.y'}        # operando de 3 bytes


def barrer(rom, lo, hi, mnemonicos=None):
    """Recorre el ROM desensamblando y devuelve {direccion: [(addr, texto)]}."""
    res = defaultdict(list)
    d = rom.data
    # El barrido lineal arrastra M/X; arranco en 8 bits (reset del 65816).
    m = x = 1
    off = 0
    n = len(d)
    while off < n:
        a = rom.offset_to_addr(off)
        if (a & 0xFFFF) < 0x8000:          # mitad baja = espejo, no codigo
            m = x = 1
            off += 1
            continue
        ins = disasm_one(d, off, a, m, x)
        if ins is None:
            off += 1
            continue
        if mnemonicos is None or ins.mnemo in mnemonicos:
            if ins.mode in MODOS_ABS16:
                v = int.from_bytes(ins.operand, 'little')
                if lo <= v <= hi:
                    res[v].append((ins.addr, ins.text))
            elif ins.mode in MODOS_ABS24:
                v = int.from_bytes(ins.operand, 'little')
                if (v & 0xFF0000) in (0x7E0000, 0x7F0000):
                    v16 = v & 0xFFFF
                    if lo <= v16 <= hi:
                        res[v16].append((ins.addr, ins.text))
        if ins.op in (0xC2, 0xE2):
            m = 1 if (ins.flags_after >> 5) & 1 else 0
            x = 1 if (ins.flags_after >> 4) & 1 else 0
        off += ins.size
    return res


def main():
    lo = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0x1D90
    hi = int(sys.argv[2], 16) if len(sys.argv) > 2 else lo
    solo = None
    if len(sys.argv) > 3:
        solo = set(sys.argv[3].upper().split(','))

    rom = SNESRom(ROM)
    print(f'ROM: {rom.path.name}')
    print(f'Buscando operandos absolutos en ${lo:04X}-${hi:04X}'
          + (f'  (solo {sorted(solo)})' if solo else ''))
    print('-' * 70)

    res = barrer(rom, lo, hi, solo)
    if not res:
        print('  ninguna referencia')
        return

    for v in sorted(res):
        bancos = defaultdict(int)
        for a, _ in res[v]:
            bancos[(a >> 16) & 0x7F] += 1
        loc = f'bancos {dict(sorted(bancos.items()))}'
        print(f'\n  ${v:04X}  ({len(res[v])} refs, {loc})')
        for a, t in res[v][:24]:
            print(f'      ${a:06X}  {t}')
        if len(res[v]) > 24:
            print(f'      ... y {len(res[v]) - 24} mas')


if __name__ == '__main__':
    main()
