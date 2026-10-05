"""
fisica.py - Buscar el patron "posicion += velocidad" en todo el ROM.

Ese patron (LDA pos; CLC; ADC vel; STA pos) es el corazon de cualquier
simulacion demovimiento. Si el juego calcula la fisica en software (y lo
hace: solo 8 escrituras a la ALU matematica del hardware en todo el ROM),
este patron tiene que existir, y su par (pos, vel) me da las direcciones
WRAM de la pelota.

Ventana: hasta N instrucciones entre LDA pos y STA pos, permitiendo
CLC/SEP/REP/XCE en medio.
"""
from __future__ import annotations

import sys
from collections import defaultdict

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, r'K:\Documents\Proyecto predeterminado\romtools')

from snes import SNESRom
from disasm import disasm_one

ROM = r'M:\win\Smash Tennis (Europe).sfc'

MODOS_ABS = ('m', 'm.x', 'm.y', 'l', 'l.x', 'l.y')
VENTANA = 9            # instrucciones maxima entre LDA pos y STA pos
NEUTROS = {'CLC', 'SEC', 'REP', 'SEP', 'XCE', 'NOP', 'INX', 'INY', 'DEX', 'DEY',
           'TXA', 'TYA', 'TXY', 'TYX', 'PHA', 'PLA'}


def valor(ins):
    if ins.mode in MODOS_ABS:
        return int.from_bytes(ins.operand, 'little')
    return None


def main():
    rom = SNESRom(ROM)
    d = rom.data
    n = len(d)

    # Primera pasada: desensamblar TODO el ROM en una lista compacta.
    print('desensamblando el ROM...', flush=True)
    instr = []          # (addr, ins)
    m = x = 1
    off = 0
    while off < n:
        a = rom.offset_to_addr(off)
        if (a & 0xFFFF) < 0x8000:
            m = x = 1
            off += 1
            continue
        ins = disasm_one(d, off, a, m, x)
        if ins is None:
            off += 1
            continue
        instr.append((off, ins))
        if ins.op in (0xC2, 0xE2):
            m = 1 if (ins.flags_after >> 5) & 1 else 0
            x = 1 if (ins.flags_after >> 4) & 1 else 0
        off += ins.size

    print(f'  {len(instr):,} instrucciones\n', flush=True)

    # Segunda pasada: buscar el patron.
    print('=== patron LDA pos ... ADC vel ... STA pos ===')
    total = len(instr)
    hallazgos = []
    for i in range(total):
        _, a_ins = instr[i]
        if a_ins.mnemo != 'LDA' or a_ins.mode not in MODOS_ABS:
            continue
        pos = valor(a_ins)
        if pos is None:
            continue
        vel = None
        vel_ins = None
        for j in range(i + 1, min(i + 1 + VENTANA, total)):
            _, b = instr[j]
            if b.mnemo in ('ADC', 'SBC'):
                v = valor(b)
                if v is not None and v != pos:
                    vel = v
                    vel_ins = b
                break
            if b.mnemo in ('STA', 'JSR', 'JSL', 'JMP', 'RTS', 'RTL', 'BRA', 'BNE', 'BEQ'):
                break
        if vel is None:
            continue
        # el STA pos debe aparecer poco despues
        for k in range(i + 1, min(i + VENTANA + 2, total)):
            _, c = instr[k]
            if c.mnemo == 'STA' and valor(c) == pos:
                hallazgos.append((a_ins.addr, pos, vel, vel_ins.addr,
                                  vel_ins.mnemo, c.addr))
                break

    print(f'  coincidencias: {len(hallazgos)}')
    print()

    # Agrupar por banco del codigo
    por_banco = defaultdict(list)
    for h in hallazgos:
        por_banco[(h[0] >> 16) & 0x7F].append(h)

    print('por banco de codigo:')
    for b in sorted(por_banco):
        print(f'  banco {b:02X}: {len(por_banco[b])}')
    print()

    # Los pares (pos, vel) mas repetidos son los buenos
    pares = defaultdict(int)
    for a_ins_addr, pos, vel, vaddr, op, saddr in hallazgos:
        pares[(pos, vel, op)] += 1
    print('=== pares (pos, vel) usados mas de una vez ===')
    for (pos, vel, op), c in sorted(pares.items(), key=lambda kv: -kv[1])[:40]:
        if c > 1:
            print(f'  $%04X %s $%04X   x%d' % (pos, op, vel, c))
    print()
    print('=== todos los pares (una vez cada uno) ===')
    vistos = set()
    for a_ins_addr, pos, vel, vaddr, op, saddr in hallazgos:
        k = (pos, vel, op)
        if k in vistos:
            continue
        vistos.add(k)
        print(f'  $%04X %s $%04X   en $%06X' % (pos, op, vel, a_ins_addr))


if __name__ == '__main__':
    main()
