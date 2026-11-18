"""
rutina.py - Desensambla una rutina del ROM siguiendo JSR/JSL y extrae
todos los destinos de escritura a direcciones absolutas (STA/STX/STY/STZ).

Motivo: la rutina de inicializacion de la pelota esta en $02F72C. Si la
sigo, sus stores me dan las direcciones WRAM donde vive la pelota, que es
justo lo que faltaba (el ranking de escrituras de WRAM lo tapa el stack).
"""
from __future__ import annotations

import sys
from collections import defaultdict

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, r'R:\Documents\Proyecto predeterminado\romtools')

from snes import SNESRom
from disasm import disasm_one

ROM = r'R:\win\Smash Tennis (Europe).sfc'

MODOS_ABS = ('m', 'm,x', 'm,y', 'l', 'l,x', 'l,y')


def destino_abs(ins) -> int | None:
    """Valor del operando si es una direccion absoluta."""
    if ins.mode in MODOS_ABS:
        return int.from_bytes(ins.operand, 'little')
    return None


def seguir(rom, entrada, max_rutinas=600, max_ins=40000):
    """Recorre la rutina y sus subrutinas.

    Devuelve (escrituras, subrutinas_vistas, n_ins) donde
    escrituras es una lista de (addr, texto, destino).
    """
    pendientes = [entrada]
    vistas = set()
    escrituras = []
    n_ins = 0

    while pendientes and len(vistas) < max_rutinas and n_ins < max_ins:
        raiz = pendientes.pop(0)
        if raiz in vistas:
            continue
        if (raiz & 0xFFFF) < 0x8000:      # solo codigo en la mitad alta
            continue

        off = rom.to_offset(raiz)
        m = x = 1                        # el 65816 arranca en 8 bits

        while n_ins < max_ins:
            if off >= len(rom.data):
                break
            a = rom.offset_to_addr(off)
            ins = disasm_one(rom.data, off, a, m, x)
            if ins is None:
                break
            n_ins += 1
            vistas.add(raiz)

            if ins.mnemo in ('STA', 'STX', 'STY', 'STZ'):
                v = destino_abs(ins)
                if v is not None:
                    escrituras.append((a, ins.text, v))

            if ins.op == 0x20:            # JSR m
                dst = int.from_bytes(ins.operand, 'little')
                if dst not in vistas:
                    pendientes.append(dst)
            elif ins.op == 0x22:          # JSL l
                dst = int.from_bytes(ins.operand, 'little')
                if dst not in vistas:
                    pendientes.append(dst)

            if ins.op in (0x60, 0x6B, 0x4C, 0x5C):   # RTS RTL JMP JML
                break
            if ins.op in (0xC2, 0xE2):               # REP / SEP
                m = 1 if (ins.flags_after >> 5) & 1 else 0
                x = 1 if (ins.flags_after >> 4) & 1 else 0

            off += ins.size
            if (a & 0xFFFF) > 0xFF00:
                break

    return escrituras, vistas, n_ins


def main():
    entrada = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0x02F72C
    rom = SNESRom(ROM)
    print(f'ROM: {rom.path.name}  ({rom.size:,} bytes)')
    print(f'Entrada: ${entrada:06X}')
    print('-' * 66)

    esc, vistas, n_ins = seguir(rom, entrada)

    print(f'Subrutinas alcanzadas: {len(vistas)}')
    print(f'Instrucciones desensambladas: {n_ins}')
    print(f'Escrituras a memoria: {len(esc)}')
    print()

    por_dest = defaultdict(list)
    for a, txt, v in esc:
        por_dest[v].append((a, txt))

    wram = {v: l for v, l in por_dest.items() if 0x0000 <= v <= 0x1FFF}
    otros = {v: l for v, l in por_dest.items() if not (0x0000 <= v <= 0x1FFF)}

    print('=== WRAM BANCO 0 ($0000-$1FFF) ===')
    for v in sorted(wram):
        sitios = ', '.join(f'${a:06X} {t}' for a, t in wram[v][:4])
        print(f'  ${v:04X}  x{len(wram[v]):2d}  {sitios}')

    print()
    print('=== OTROS DESTINOS ===')
    for v in sorted(otros)[:80]:
        t = otros[v][0][1]
        print(f'  ${v:06X}  x{len(otros[v]):2d}  {t}')

    print()
    print('=== SUBRUTINAS ALCANZADAS ===')
    linea = []
    for v in sorted(vistas):
        linea.append(f'${v:06X}')
        if len(linea) == 8:
            print('  ' + ' '.join(linea))
            linea = []
    if linea:
        print('  ' + ' '.join(linea))


if __name__ == '__main__':
    main()
