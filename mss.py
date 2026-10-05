"""
mss.py - Leer el save state de Mesen para sacar los registros del Mode 7.

LA IDEA
=======
No puedo manejar los menus de Mesen2 (es una app de Avalonia y el teclado
sintetico no llega). Pero hay un atajo: Mesen guarda el estado COMPLETO del
emulador en los save states, y el PPU de SNES incluye los parametros de Mode 7
(la matriz y el centro). Si consigo leerlos de un .mss, no necesito ejecutar
nada.

EL FORMATO
==========
    4D 53 53 01   "MSS" + version
    ...           unos campos de cabecera
    78 01         inicio de un flujo zlib

En este fichero el zlib arranca en el offset 0x22.

QUE BUSCO
=========
Los registros de Mode 7 del PPU de SNES son:
    $211D M7SEL    $211E M7A   $211F M7B   $2120 M7C   $2121 M7D
    $2122 M7X  (centro X)   $2123 M7Y  (centro Y)

Mesen los llama Mode7CenterX/Y y Mode7A..D. En un estado tipico de tennis:
    Mode7CenterY vale unos miles (el horizonte, lejos del suelo)
    Mode7CenterX vale lo que la camara haya movido
    Mode7A..D valen el zoom (cerca de $0100 = 1.0 en 8.8)

Con UN solo save state no puedo diferenciar campos por diferencia. Pero si
encuentro la seccion del PPU, los valores de 16 bits con forma de matriz y
centro se distinguen solos: son pocos y muy Característicos.
"""
from __future__ import annotations

import sys
import zlib
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

MSS = Path(r'K:\Documents\Mesen2\SaveStates\Smash Tennis (Europe)_11.mss')


def descomprimir(d):
    """Localiza el flujo zlib y lo descomprime entero."""
    pos = 0
    intentos = []
    while True:
        i = d.find(b'\x78', pos)
        if i < 0 or i > len(d) - 4:
            break
        if d[i + 1] not in (0x01, 0x5E, 0x9C, 0xDA):
            pos = i + 1
            continue
        try:
            out = zlib.decompressobj()
            data = out.decompress(d[i:])
            if len(data) > 1000:
                intentos.append((i, data, len(out.unused_data)))
                if len(intentos) >= 3:
                    break
            pos = i + 1
        except zlib.error:
            pos = i + 1
    return intentos


def main():
    d = MSS.read_bytes()
    print(f'fichero: {MSS.name}   {len(d)} bytes')
    print(f'firma  : {d[:4].hex(" ")}   {"MSS OK" if d[:3] == b"MSS" else "NO"}')
    print()

    print('=' * 70)
    print('CABECERA (antes del zlib)')
    print('=' * 70)
    print()
    for i in range(0, 0x22, 4):
        v = int.from_bytes(d[i:i + 4], 'little')
        print(f'  +{i:02X}   {d[i:i+4].hex(" ")}   {v:>10}   0x{v:08X}')
    print()

    print('=' * 70)
    print('DESCOMPRIMIENDO')
    print('=' * 70)
    print()
    intentos = descomprimir(d)
    if not intentos:
        print('  no he encontrado un flujo zlib')
        return
    off, data, unused = intentos[0]
    print(f'  el zlib empieza en el offset 0x{off:X}')
    print(f'  datos descomprimidos: {len(data)} bytes')
    print(f'  sobrante sin descomprimir: {unused} bytes')
    print()

    print('=' * 70)
    print('LA CABECERA DE LO DESCOMPRIMIDO')
    print('=' * 70)
    print()
    for i in range(0, min(96, len(data)), 16):
        b = data[i:i + 16]
        asc = ''.join(chr(c) if 32 <= c < 127 else '.' for c in b)
        print(f'  {i:06x}  {b.hex(" "):<48}  {asc}')
    print()

    print('=' * 70)
    print('CADENAS LEGIBLES DENTRO')
    print('=' * 70)
    print()
    import re
    cadenas = [m.group().decode('ascii') for m in
               re.finditer(rb'[\x20-\x7E]{5,}', data)]
    print(f'  {len(cadenas)} cadenas')
    for c in cadenas[:50]:
        print(f'    {c}')
    print()

    print('=' * 70)
    print('BUSCANDO VALORES DE 16 BITS "TIPO MODO 7"')
    print('=' * 70)
    print()
    print('  La matriz M7A..M7D esta en 8.8 fijo: 1.0 = $0100 = 256.')
    print('  El centro M7X/M7Y son coordenadas de pantalla de Mode 7, o sea')
    print('  varios miles de pixeles del plano del fondo.')
    print('  Se listan los valores de 16 bits del rango plausible, con su')
    print('  posicion, para luego identificar cual es cual.')
    print()
    print(f'  {"offset":>9}{"valor":>9}  ')
    candidatos = []
    for i in range(0, len(data) - 1):
        v = int.from_bytes(data[i:i + 2], 'little')
        if 0x0080 <= v <= 0x0400:          # la escala de la matriz
            candidatos.append((i, v, 'matriz?'))
        elif 0x0400 <= v <= 0x6000:        # el centro
            candidatos.append((i, v, 'centro?'))
    print(f'  {len(candidatos)} valores en rango')
    for i, v, k in candidatos[:60]:
        print(f'  {i:>9} {v:>9}   0x{v:04X}  {k}')
    print()
    if len(candidatos) > 60:
        print(f'  ... y {len(candidatos) - 60} mas')


if __name__ == '__main__':
    main()
