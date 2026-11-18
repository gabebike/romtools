"""
rom7d.py - EL MODO 7, CON EL MAPA DE REGISTROS CORRECTO.

YO TENIA EL MAPA MAL
====================
En rom7b.py puse la matriz en $211B-$211E y el centro en $2128/$2129. Eso es
FALSO. El mapa real del PPU de SNES (el O166) es:

    $2105  BGMODE      bit3 = 1 selecciona Mode 7
    $211D  M7SEL       1 o 2: cual de los dos fondos entra en Mode 7
    $211E  M7A         matriz, parte baja   \
    $211F  M7B         matriz, parte baja    |
    $2120  M7C         matriz, parte baja    |
    $2121  M7D         matriz, parte baja   /
    $2122  M7X         centro X   <-- AQUI va el paneo lateral
    $2123  M7Y         centro Y   <-- aqui va el horizonte

Asi que el centro NO esta en $2128/$2129, sino en $2122/$2123. Y $211D-$2123
si estan dentro del rango que yo buscaba, y no aparecieron. Eso significa que
el juego no los escribe de forma literal.

LA VIA INDIRECTA
================
Dato clave: "STA $2100,Y" (99 00 21) aparece CERO veces, y en toda la ROM hay
solo 32 accesos a registros del PPU. Ningun juego de SNES de 1996 puede
escribir tan pocas veces el PPU: hasta el mas tonto tiene que poner el BGMODE
alguna vez.

La explicacion es la escritura INDIRECTA, que es lo que hacen los juegos cuando
tienen muchos registros que cambiar:

    PHA
    LDA #$21
    PHA
    PLA
    STA $2110      <- aqui va el NUMERO del registro (0x00..0x3F)
    PLA
    STA $2111      <- aqui va el VALOR

$2110 es "write PPU twice" con el indice del registro y $2111 con el dato.
O sea que $2105 no aparece NUNCA como texto, y por eso no se encuentra. Es
justo lo que vi: los bytes 05 08 que salen por ahi son opcodes, no registros.

ASI QUE SE BUSCA:
  1. Escrituras a $2110 y $2111 (la via indirecta).
  2. Cerca de cada una, el valor que se carga antes (LDA #nn) -> ese nn es el
     numero de registro. Si vale 0x05, ahi se pone BGMODE.
  3. Y el valor que se escribe (LDA #nn) -> si vale 0x08, es Mode 7.
  4. Los registros 0x22 y 0x23 (M7X, M7Y) con los centros.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

ROM = Path(r'R:\win\Smash Tennis (Europe).sfc')
LOROM = True

MAPA = {
    0x05: 'BGMODE', 0x0D: 'BG1DTA', 0x0F: 'BG1DTB',
    0x1D: 'M7SEL', 0x1E: 'M7A', 0x1F: 'M7B', 0x20: 'M7C', 0x21: 'M7D',
    0x22: 'M7X (centro X)', 0x23: 'M7Y (centro Y)',
    0x24: 'CGWSEL', 0x25: 'CGADSUB', 0x26: 'CGX',
}


def a_rom(off):
    if LOROM:
        return ((off & 0x7FFF) * 2) + ((off >> 14) & 3) * 0x8000
    return 0xC00000 + off * 2


def buscar(d, pat):
    out, i = [], d.find(pat)
    while i >= 0:
        out.append(i)
        i = d.find(pat, i + 1)
    return out


def contexto(d, pos, n=18):
    return d[max(0, pos - n):pos + n]


def main():
    d = ROM.read_bytes()
    print(f'ROM: {ROM.name}   {len(d)} bytes   LoROM')
    print()

    print('=' * 76)
    print('1. LOS REGISTROS DE MODO 7, BUSCADOS POR SU NOMBRE REAL')
    print('=' * 76)
    print()
    for reg, nom in MAPA.items():
        sitios = []
        for op in (0x85, 0x86, 0x99, 0x9D, 0xB9, 0xBD, 0x8F, 0x8E):
            sitios += [(p, op) for p in buscar(d, bytes([op, reg, 0x21]))]
        if not sitios:
            continue
        sitios.sort()
        print(f'  ${reg:02X}  {nom:<18}{len(sitios):>4} acceso(s) literal(es)')
        for p, op in sitios[:6]:
            print(f'      ROM ${a_rom(p):06X}  op {op:02X}   '
                  f'{contexto(d, p, 10).hex(" ")}')
    print()
    print('  Si M7X/M7Y ($22/$23) no salen, la escritura es indirecta.')
    print()

    print('=' * 76)
    print('2. LA VIA INDIRECTA: ESCRITURAS A $2110 Y $2111')
    print('=' * 76)
    print()
    print('  $2110 = numero de registro, $2111 = valor.')
    print('  Con eso el numero de registro (0x00..0x3F) no aparece nunca como')
    print('  operando: es un dato Immediate (LDA #nn) que se carga antes.')
    print()
    for reg in (0x10, 0x11):
        print(f'  --- $21{reg:02X} ---')
        for op in (0x85, 0x99, 0x9D, 0x8F):
            for p in buscar(d, bytes([op, reg, 0x21])):
                print(f'      ROM ${a_rom(p):06X}  op {op:02X}   '
                      f'{contexto(d, p, 14).hex(" ")}')
        print()

    print('=' * 76)
    print('3. EL PATRON TIPICO DE LA ESCRITURA INDIRECTA')
    print('=' * 76)
    print()
    print('  En ensamblador tipico de SNES:')
    print()
    print('      A9 21     LDA #$21')
    print('      85 10     STA $2110      <- indice del registro')
    print('      A9 nn     LDA #nn        <- el VALOR')
    print('      85 11     STA $2111')
    print()
    print('  Se busca la secuencia "A9 21 85 10" (LDA #$21 ; STA $2110).')
    print()
    pat = bytes([0xA9, 0x21, 0x85, 0x10])
    hits = buscar(d, pat)
    print(f'  "LDA #$21 ; STA $2110" aparece {len(hits)} veces')
    for p in hits[:12]:
        print(f'      fichero 0x{p:06X}  ROM ${a_rom(p):06X}')
        print(f'        {contexto(d, p, 16).hex(" ")}')
    print()

    print('=' * 76)
    print('4. ¿QUE REGISTRO SE ESCRIBE Y CON QUE VALOR?')
    print('=' * 76)
    print()
    print('  Para cada escritura a $2110, se mira el LDA #nn que va justo antes')
    print('  (el numero de registro) y el LDA #nn que va justo despues (el')
    print('  valor). Si el registro es 0x05 (BGMODE) y el valor tiene el bit 3')
    print('  puesto, es un arranque de Mode 7.')
    print()
    for p in hits:
        reg = None
        for back in range(3, 14):
            q = p - back
            if q >= 0 and d[q] == 0xA9:
                reg = d[q + 1]
                break
        val = None
        for fwd in range(4, 14):
            q = p + fwd
            if q < len(d) - 1 and d[q] == 0xA9:
                val = d[q + 1]
                break
        nom = MAPA.get(reg, '') if reg is not None else ''
        marca = ''
        if reg == 0x05 and val is not None and (val & 0x08):
            marca = '   <<<<<< ARRANQUE DE MODO 7'
        if reg in (0x22, 0x23):
            marca = '   <-- centro de la camara'
        if reg is not None:
            print(f'      ROM ${a_rom(p):06X}  registro ${reg:02X} '
                  f'{nom:<16} valor '
                  f'{("0x%02X" % val) if val is not None else "?"}{marca}')
    print()

    print('=' * 76)
    print('LECTURA')
    print('=' * 76)
    print()


if __name__ == '__main__':
    main()
