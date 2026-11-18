"""
rom7c.py - EL MODO 7 EN LA ROM, POR LA VIA DE LAS TABLAS.

POR QUE ROM7.py NO ENCONTRO NADA
================================
Buscaba "STA $2105" con los bytes 85 05 21 (store al direct page). No hay
ninguno. Ni a $2105, ni a $211B-$211E (matriz), ni a $2128/$2129 (centro).
Solo 32 accesos a registros del PPU en toda la ROM, y ningun $2105.

Eso NO significa que no haya Mode 7. Significa que el juego no escribe los
registros de forma literal: los recorre desde una TABLA de pares
(registro, valor) con "STA $2100,Y" (bytes 99 00 21) y un contador. En ese
montaje $2105 NUNCA aparece como texto, porque es el byte 5 de la tabla.

ASI QUE HAY QUE BUSCAR LA TABLA
===============================
Un ajuste de Mode 7 se inicializa con esta secuencia de pares:

    05 08     BGMODE = 0x08  -> MODO 7        <-- la firma
    1F 01     SETAFFINE = 1  -> aplicar la matriz
    1B 00     M00 bajo
    1C 00     M01 bajo       (normalmente $00 $00 = 1.0 en 8.8)
    1D 00     M10 bajo
    1E 00     M11 bajo
    28 xx     M31 bajo       (centro X: aqui va el Paneo lateral)
    29 xx     M32 bajo       (centro Y: el horizonte)

La firma inequivoca es 05 08. Se buscan:
    - 05 08  (BGMODE = modo 7)
    - 05 09  (BGMODE = 9, modo 7 con fondo de 16 bits)
    - 05 08 seguido de cerca 1F 01
    - la matriz de identidad 1B 00 1C 00 1D 00 1E 00
    - pares 28/29 con valores "grandes" (el centro va en pixeles de Mode 7,
      que suelen ser de 4 a 5 digitos en decimal)
"""
from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

ROM = Path(r'R:\win\Smash Tennis (Europe).sfc')
LOROM = True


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


def tabla_cerca(d, pos, ventana=48):
    """Dumped bytes alrededor, en hexadecimal y en decimal."""
    ini = max(0, pos - ventana)
    fin = min(len(d), pos + ventana)
    b = d[ini:fin]
    return b


def main():
    d = ROM.read_bytes()
    print(f'ROM: {ROM.name}   {len(d)} bytes')
    print()

    print('=' * 74)
    print('1. LA FIRMA DE MODO 7:  05 08  (BGMODE = 0x08)')
    print('=' * 74)
    print()
    firmas = buscar(d, bytes([0x05, 0x08]))
    print(f'  "05 08" aparece {len(firmas)} veces')
    modo79 = buscar(d, bytes([0x05, 0x09]))
    print(f'  "05 09" (modo 7 de 16 bits) aparece {len(modo79)} veces')
    print()
    print('  Las 12 primeras, con 30 bytes de contexto:')
    for pos in firmas[:12]:
        ctx = tabla_cerca(d, pos, 15)
        print(f'    fichero 0x{pos:06X}  ROM ${a_rom(pos):06X}   {ctx.hex(" ")}')
    print()

    print('=' * 74)
    print('2. SETAFFINE:  1F 01')
    print('=' * 74)
    print()
    sa = buscar(d, bytes([0x1F, 0x01]))
    print(f'  "1F 01" aparece {len(sa)} veces')
    for pos in sa[:8]:
        ctx = tabla_cerca(d, pos, 15)
        print(f'    fichero 0x{pos:06X}  ROM ${a_rom(pos):06X}   {ctx.hex(" ")}')
    print()

    print('=' * 74)
    print('3. LA MATRIZ DE IDENTIDAD:  1B 00 1C 00 1D 00 1E 00')
    print('=' * 74)
    print()
    ident = buscar(d, bytes([0x1B, 0x00, 0x1C, 0x00, 0x1D, 0x00, 0x1E, 0x00]))
    print(f'  aparece {len(ident)} veces')
    for pos in ident[:8]:
        ctx = tabla_cerca(d, pos, 16)
        print(f'    fichero 0x{pos:06X}  ROM ${a_rom(pos):06X}   {ctx.hex(" ")}')
    print()
    ident2 = buscar(d, bytes([0x1B, 0x00, 0x1C, 0x00, 0x1D, 0x00, 0x1E, 0xFF]))
    print(f'  con M11 alto = $FF (0.996): {len(ident2)} veces')
    for pos in ident2[:8]:
        ctx = tabla_cerca(d, pos, 16)
        print(f'    fichero 0x{pos:06X}  ROM ${a_rom(pos):06X}   {ctx.hex(" ")}')
    print()

    print('=' * 74)
    print('4. LOS PARES 28/29 (M31, M32 = centro de la camara)')
    print('=' * 74)
    print()
    print('  El centro de la camara en Mode 7 va en coordenadas de pantalla de')
    print('  Mode 7, que suelen ser de 4 a 5 digitos. Se buscan los bytes 0x28')
    print('  y 0x29 seguidos de 4 bytes "grandes" (>0x60).')
    print()
    print('  OJO: 0x28 y 0x29 son TAMBIEN opcodes 65816 muy comunes (PLP, BMI),')
    print('  asi que hay falsos positivos. Solo valen los que estan dentro de')
    print('  una tabla de registros del PPU, y eso se reconoce por el contexto.')
    print()
    candidatos = []
    for pos in range(len(d) - 5):
        if d[pos] == 0x28 and d[pos + 3] == 0x29:
            if d[pos + 1] > 0x60 or d[pos + 4] > 0x60:
                candidatos.append(pos)
    print(f'  candidatos "28 xx xx xx 29 xx xx xx": {len(candidatos)}')
    for pos in candidatos[:14]:
        ctx = tabla_cerca(d, pos, 12)
        print(f'    fichero 0x{pos:06X}  ROM ${a_rom(pos):06X}   {ctx.hex(" ")}')
    print()

    print('=' * 74)
    print('5. BUSQUEDA DE LA TABLA COMPLETA DE MODO 7')
    print('=' * 74)
    print()
    print('  Se busca la secuencia completa tipica de un arranque de Mode 7,')
    print('  con los valores de registro en orden y los valores dentro de')
    print('  rango plausible:')
    print()
    print('    05 08  1F 01  1B ??  1C ??  1D ??  1E ??  28 ??  29 ??')
    print()
    encontrados = []
    for pos in range(len(d) - 24):
        if d[pos] != 0x05 or d[pos + 1] != 0x08:
            continue
        # los siguientes registros esperados
        seq = [0x1F, 0x1B, 0x1C, 0x1D, 0x1E]
        ok = True
        for k, reg in enumerate(seq):
            if d[pos + 3 + k * 2] != reg:
                ok = False
                break
        if ok:
            encontrados.append(pos)
    print(f'  arranques de Mode 7 completos: {len(encontrados)}')
    for pos in encontrados[:10]:
        ctx = tabla_cerca(d, pos, 28)
        print(f'    fichero 0x{pos:06X}  ROM ${a_rom(pos):06X}')
        print(f'      {ctx.hex(" ")}')
    print()

    print('=' * 74)
    print('6. LA TABLA DE REGISTROS DEL PPU (la que recorre el codigo)')
    print('=' * 74)
    print()
    print('  Se busca "STA $2100,Y" = 99 00 21, y se mira de donde saca el valor.')
    print()
    sta = buscar(d, bytes([0x99, 0x00, 0x21]))
    print(f'  "STA $2100,Y" en {len(sta)} sitios')
    for pos in sta:
        ctx = tabla_cerca(d, pos, 20)
        print(f'    fichero 0x{pos:06X}  ROM ${a_rom(pos):06X}')
        print(f'      {ctx.hex(" ")}')
        # los 6 bytes anteriores suelen ser la carga desde la tabla
        ant = d[max(0, pos - 10):pos]
        print(f'      previo: {ant.hex(" ")}')
    print()

    print('=' * 74)
    print('LECTURA')
    print('=' * 74)
    print()
    if encontrados:
        print('  HAY un arranque de Mode 7 en la ROM. Se puede reconstruir.')
    elif firmas:
        print('  Hay "05 08" pero no en el contexto de una tabla de PPU.')
        print('  Puede ser un dato, no un registro. Habria que mirar el codigo')
        print('  de alrededor para decidir.')
    else:
        print('  NO hay ni siquiera los bytes "05 08" en la ROM.')
        print()
        print('  Eso, con solo 32 accesos a registros del PPU en todo el juego,')
        print('  es muy raro para un juego de SNES. Dos explicaciones:')
        print('    a) el mapping del ROM no es el que se supone (LoROM/HiROM,')
        print('       ExHiROM, o cabecera desplazada)')
        print('    b) la ROM esta cifrada o comprimida')
        print('  Habria que comprobar el vector de reset para saber el mapping.')


if __name__ == '__main__':
    main()
