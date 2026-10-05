"""
rom8.py - ¿ES ESTE EL CODIGO? Comprueba el mapping con los vectores.

POR QUE HAY QUE COMPROBARLO
===========================
He encontrado que el juego escribe los registros del PPU 32 veces en 1 MB, y
solo UNA a $2110, y NUNCA a $2111. Eso no puede ser: hasta el juego mas simple
tiene que poner el BGMODE ($2105) para elegir el modo de los fondos, y eso
significa escribir en el PPU. Y si usara la via indirecta (indice a $2110,
dato a $2111), $2111 se escribiria constantes.

Tres explicaciones, y hay que separarlas:
  a) El mapping del ROM no es el que se supone. Entonces todo lo anterior
     esta mirando datos donde deberia haber codigo.
  b) El juego escribe el PPU con una rutina que recibe el numero de registro
     en un registro y lo suma, y esa suma no deja los bytes 21 xx que yo busco.
  c) El fichero no es una imagen de ROM pura.

EL CHECK
========
La cabecera SNES tiene los vectores de excepcion al final:
    $FFE0 NMI, $FFE4 RESET, $FFE8 IRQ, ... $FFFC COP

Para LoROM, $FFE0-$FFFF estan en el fichero en 0x7FE0-0x7FFF.
El vector de reset da la direccion de inicio. Si el mapping es correcto, esa
direccion debe caer dentro del propio banco (8000-FFFF), y el codigo de ahi
debe parecer 65816 (empezar por un reset tipico: SEI, CLC, XCE, REP #$30).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

ROM = Path(r'M:\win\Smash Tennis (Europe).sfc')
LOROM = True

# opcodes 65816 usados para reconocer codigo real
CODE = {
    0x18: 'CLC', 0x38: 'SEC', 0xFB: 'XCE', 0xD8: 'CLD', 0x78: 'SEI',
    0xA9: 'LDA #', 0xA2: 'LDX #', 0xA0: 'LDY #', 0xAD: 'LDA abs',
    0xBD: 'LDA abs,X', 0xB9: 'LDA abs,Y', 0x8D: 'STA abs', 0x9D: 'STA abs,X',
    0x99: 'STA abs,Y', 0x85: 'STA dp', 0xE8: 'INX', 0xC8: 'INY', 0xCA: 'DEX',
    0x88: 'DEY', 0x4C: 'JMP abs', 0x6B: 'RTL', 0x60: 'RTS', 0x40: 'RTI',
    0x20: 'JSR abs', 0xC2: 'REP #', 0xE2: 'SEP #', 0xDA: 'PHX', 0x5A: 'PHY',
    0xFA: 'PLX', 0x7A: 'PLY', 0xAA: 'TAX', 0xA8: 'TAY', 0x8A: 'TXA',
    0x98: 'TYA', 0x48: 'PHA', 0x68: 'PLA', 0x08: 'PHP', 0x28: 'PLP',
    0x0A: 'ASL A', 0x4A: 'LSR A', 0x29: 'AND #', 0x09: 'ORA #', 0x49: 'EOR #',
    0xC9: 'CMP #', 0xC0: 'CPY #', 0xE0: 'CPX #',
}


def a_rom(off):
    if LOROM:
        return ((off & 0x7FFF) * 2) + ((off >> 14) & 3) * 0x8000
    return 0xC00000 + off * 2


def off_de(addr, tam):
    """Direccion de ROM -> offset de fichero (LoROM)."""
    if LOROM:
        return ((addr & 0x7FFF) << 1) | ((addr >> 15) << 14)
    return ((addr & 0x3FFFFF) << 1) - 0xC00000


def desensamblar(d, off, n=24):
    """Imprime n bytes como 65816 aproximado."""
    out = []
    for i in range(n):
        p = off + i
        if p >= len(d):
            break
        op = d[p]
        largo = 1
        txt = CODE.get(op, f'??? {op:02X}')
        if op in (0xA9, 0xA2, 0xA0, 0xC2, 0xE2, 0xC9, 0xC0, 0xE0, 0x29,
                  0x09, 0x49):
            largo = 3
            if p + 2 < len(d):
                txt += ' #$%02X%02X' % (d[p + 1], d[p + 2])
        elif op in (0xAD, 0xBD, 0xB9, 0x8D, 0x9D, 0x99, 0x4C, 0x20, 0x85,
                    0xA5, 0xA6, 0xA4, 0x84, 0x86, 0xC5, 0xC6, 0xE5):
            largo = 3
            if p + 2 < len(d):
                txt += ' $%02X%02X' % (d[p + 1], d[p + 2])
        out.append((p, txt))
    return out[:n]


def main():
    d = ROM.read_bytes()
    print(f'ROM: {ROM.name}   {len(d)} bytes')
    print()
    print('=' * 74)
    print('1. LOS VECTORES DE EXCEPCION')
    print('=' * 74)
    print()
    base = 0x7FC0
    print(f'  cabecera en 0x{base:06X}')
    print()
    print('  OJO: la cabecera SNES es de 32 bytes (0x00-0x1F) y los vectores')
    print('  empiezan en 0x20. La primera version de este script los leia en')
    print('  0x00, que es el TITULO, y por eso salia $4D53 = "MS" y $4554 =')
    print('  "ET": era ASCII, no vectores.')
    print()
    nombres = [('NMI', 0x20), ('RESET', 0x22), ('IRQ', 0x24), ('COP', 0x26)]
    for nom, k in nombres:
        addr = int.from_bytes(d[base + k:base + k + 2], 'little')
        print(f'  {nom:<7} -> ${addr:04X}   '
              f'(offset de fichero 0x{off_de(addr, len(d)):06X})')
    print()

    reset = int.from_bytes(d[base + 0x22:base + 0x24], 'little')
    print('=' * 74)
    print('2. EL CODIGO DEL VECTOR DE RESET')
    print('=' * 74)
    print()
    print(f'  el reset apunta a ${reset:04X}')
    off = off_de(reset, len(d))
    print(f'  offset de fichero: 0x{off:06X}')
    print()
    ctx = d[max(0, off - 8):off + 32]
    print('  bytes en la zona:')
    print(f'    {ctx.hex(" ")}')
    print()
    print('  desensamblado aproximado desde el reset:')
    for p, txt in desensamblar(d, off, 20):
        print(f'    ${a_rom(p):06X}   {txt}')
    print()

    print('=' * 74)
    print('3. ¿CUANTO CODIGO HAY EN LA ROM?')
    print('=' * 74)
    print()
    # Un banco lleno de codigo tiene una densidad alta de opcodes comunes.
    # Un banco de datos tiene muchos $00 y bytes altos.
    opcodes_comunes = set(CODE)
    banco = 0x40000      # el segundo tercio, tipicamente codigo
    trozo = d[banco:banco + 0x8000]
    comunes = sum(1 for b in trozo if b in opcodes_comunes)
    ceros = sum(1 for b in trozo if b == 0x00)
    print(f'  banco en 0x{banco:06X} (32 KiB leidos):')
    print(f'    bytes que son opcode conocido: {comunes} '
          f'({100 * comunes / len(trozo):.1f}%)')
    print(f'    bytes a cero:                  {ceros} '
          f'({100 * ceros / len(trozo):.1f}%)')
    print()
    print('  Un banco de codigo 65816 normal tiene mas del 60% de opcodes')
    print('  conocidos. Muy por debajo es dato, no codigo.')
    print()

    print('=' * 74)
    print('4. DISTRIBUCION POR BANCOS (bus 16 KiB)')
    print('=' * 74)
    print()
    print(f'  {"offset":>10}{"comunes":>9}{"ceros":>8}   veredicto')
    for off0 in range(0, len(d), 0x10000):
        t = d[off0:off0 + 0x10000]
        cm = sum(1 for b in t if b in opcodes_comunes)
        ce = sum(1 for b in t if b == 0x00)
        pct = 100 * cm / len(t)
        if pct > 55:
            v = 'CODIGO'
        elif pct > 40:
            v = 'mezcla'
        else:
            v = 'DATOS'
        print(f'  0x{off0:08X}{cm:>9}{ce:>8}   {v} ({pct:.0f}%)')
    print()
    print('  En LoROM los bancos 00-7D y 80-FF estan espejados: el contenido')
    print('  del banco $80 es el mismo que el del $00 pero en el offset +32K.')


if __name__ == '__main__':
    main()
