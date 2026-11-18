"""
rom7.py - Donde esta el codigo de Mode 7 (la camara panoramica) en la ROM.

POR QUE ESTO
============
La afirmacion es que la camara se desplaza lateralmente y muestra lo que hay
fuera del recuadro. En SNES eso solo se puede hacer con un fondo en Mode 7: el
PPU (el chip de imagen, el O166) tiene un modo donde cada linea de scanline se
transforma con una matriz 2x2 y un centro. Si la camara se mueve, el juego
reescribe la matriz (M00, M01, M10, M11) y el centro (M31, M32) en cada
fotograma.

Asi que la pregunta es directa: hay escrituras a esos registros?

LOS REGISTROS DEL PPU
=====================
  $2105  BGMODE      bit3 = 1 selecciona Mode 7
  $211B  M00   $211C M01   $211D M10   $211E M11   (matriz, parte baja)
  $211F  SETAFFINE      = 1 aplica la matriz a los dos screens
  $2128  M31   $2129 M32    (centro de la rotacion)
  $2130  CGWS   bit0 modo de pantalla, bits 5-7 que capas se ven

Un Mode 7 de verdad escribe $2105 con un valor que tenga el bit 3 puesto, y
tocando los cuatro registros de la matriz y los dos del centro.

CODIGOS 65816 QUE BUSCO
=======================
  85 xx yy    STA dp      -> store al direct page
  86 xx yy    STX dp
  8F xx yy 00 00   STA.l
  8E xx yy 00 00   STX.l
Con DP=0 (lo normal), "STA $2105" son los bytes 85 05 21.
"""
from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

ROM = Path(r'R:\win\Smash Tennis (Europe).sfc')
HIROM_BASE = 0xC0000000      # banco hi del espacio de 24 bits


def cabecera(d):
    """Parsea la cabecera SNES en las dos posiciones posibles."""
    print('=' * 70)
    print('CABECERA')
    print('=' * 70)
    print()
    tam = len(d)
    print(f'  tamano: {tam} bytes = {tam // 1024} KiB')
    print()
    for nombre, off in (('LoROM  (0xFFC0 -> fichero 0x7FC0)', 0x7FC0),
                        ('HiROM  (0xFFC0 -> fichero 0xFFC0)', 0xFFC0)):
        if off + 32 > tam:
            continue
        b = d[off:off + 32]
        titulo = bytes(b[0:20]).decode('ascii', 'replace')
        titulo = ''.join(c if 32 <= ord(c) < 127 else '.' for c in titulo)
        maker = bytes(b[0x21:0x22]).decode('ascii', 'replace')
        # el checksum esta en 0x2C-0x2D y su complemento en 0x2E-0x2F
        chk = int.from_bytes(b[0x2E:0x30], 'little')
        comp = int.from_bytes(b[0x2C:0x2E], 'little')
        # vectores: reset en 0x3C-0x3D (LoROM), cop/brk/nmi/irq despues
        print(f'  {nombre}')
        print(f'    titulo:  "{titulo.strip()}"')
        print(f'    maker:   {maker!r}')
        print(f'    checksum: {chk:04X}  complemento: {comp:04X}  '
              f'{"COINCIDEN" if (chk + comp) & 0xFFFF == 0xFFFF else "NO"}')
        if len(b) > 0x25:
            print(f'    tipo de ROM: byte 0x25 = {b[0x25]:02X}')
        print()


def buscar(d, patron):
    """Devuelve todas las posiciones del patron."""
    res = []
    i = d.find(patron)
    while i >= 0:
        res.append(i)
        i = d.find(patron, i + 1)
    return res


def a_rom(off, hirom=True):
    """Offset de fichero -> direccion de ROM, para poder citarlo."""
    if hirom:
        addr = HIROM_BASE + off * 2
    else:
        addr = (off & 0x7FFF) * 2 + ((off >> 14) & 3) * 0x8000
    return addr


def main():
    d = ROM.read_bytes()
    cabecera(d)

    print('=' * 70)
    print('BUSCANDO ESCRITURAS A LOS REGISTROS DE MODE 7')
    print('=' * 70)
    print()
    print('Con DP=0, "STA $21xx" son los bytes 85 xx 21. Se buscan todas.')
    print()

    objetivo = {
        0x05: 'BGMODE   (bit3 = Mode 7)',
        0x1B: 'M00      (matriz)',
        0x1C: 'M01      (matriz)',
        0x1D: 'M10      (matriz)',
        0x1E: 'M11      (matriz)',
        0x1F: 'SETAFFINE',
        0x28: 'M31      (centro)',
        0x29: 'M32      (centro)',
        0x30: 'CGWS     (capas visibles)',
    }

    total = 0
    for reg, nom in objetivo.items():
        # STA dp / STX dp / INC dp / DEC dp sobre $21xx
        sitios = []
        for op, mn in ((0x85, 'STA'), (0x86, 'STX'), (0xA5, 'LDA'),
                       (0xA6, 'LDX'), (0xE5, 'INC'), (0xC6, 'DEC')):
            pat = bytes([op, reg, 0x21])
            for pos in buscar(d, pat):
                sitios.append((pos, mn))
        if not sitios:
            continue
        sitios.sort()
        total += len(sitios)
        print(f'  $21{reg:02X}  {nom}')
        print(f'      {len(sitios)} acceso(s)')
        for pos, mn in sitios[:8]:
            ctx = d[max(0, pos - 6):pos + 8]
            print(f'      fichero 0x{pos:06X}  ROM ${a_rom(pos):06X}  {mn} '
                  f'$21{reg:02X}   ...{ctx.hex(" ")}...')
        if len(sitios) > 8:
            print(f'      ... y {len(sitios) - 8} mas')
        print()

    print(f'  total de accesos a registros $21xx: {total}')

    print()
    print('=' * 70)
    print('LOS VALORES QUE SE ESCRIBEN EN BGMODE ($2105)')
    print('=' * 70)
    print()
    print('El bit 3 (0x08) es el que selecciona Mode 7. Interesa ver si')
    print('alguna vez se pone a 1.')
    print()
    encontrados = []
    for pos in buscar(d, bytes([0x85, 0x05, 0x21])):
        # mirar que hay antes: un LDA #nn inmediato (A9 nn) o un LDX/STX
        ctx = d[max(0, pos - 12):pos + 6]
        encontrados.append((pos, ctx))
    for pos, ctx in encontrados[:20]:
        print(f'  fichero 0x{pos:06X}  ROM ${a_rom(pos):06X}   '
              f'prefijo: {ctx.hex(" ")}')
    print()
    print(f'  escrituras a $2105: {len(encontrados)}')
    print()
    print('  Valores inmediatos A9 nn justo antes (el byte A9 carga un valor')
    print('  de 8 bits y suele ser el operando de la escritura):')
    for pos, ctx in encontrados:
        for k in range(len(ctx) - 1):
            if ctx[k] == 0xA9 and k + 2 < len(ctx):
                pass
    vistos = set()
    for pos in buscar(d, bytes([0x85, 0x05, 0x21])):
        for back in range(1, 9):
            p = pos - back
            if p >= 0 and d[p] == 0xA9:
                val = d[p + 1]
                if val not in vistos:
                    vistos.add(val)
                break
    for v in sorted(vistos):
        modo7 = '  <-- bit3 A 1: MODO 7' if v & 0x08 else ''
        print(f'      0x{v:02X} = {v:3d}{modo7}')


if __name__ == '__main__':
    main()
