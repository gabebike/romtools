"""
scrolldif.py - QUE CAMBIA Y QUE NO, EN EL ESTADO DEL PPU.

POR QUE
=======
El centro de Mode 7 (centerX, centerY, que son M7X y M7Y) se leyeron durante
5282 frames del modo atraccion y NO SE MOVIERON NUNCA: 128 y 56 clavados. La
matriz (M7A..M7D) si cambia, pero eso es una transformacion lineal de 2x2, y
cambiar la matriz solo puede rotar o escalar, no trasladar.

O sea que el paneo que medi en 1801 capturas NO sale del centro de Mode 7.
Quedan dos candidatas:

    1. los scroll de la capa, que en Mode 7 sustituyen al centro cuando
       M7SEL tiene los bits 2 y 3 activados
    2. las mascaras de ventana, que desplazan la pantalla entera

m7scroll.lua ha logueado TODAS las claves del PPU cuyo nombre contiene scroll,
mask, window, offset, mode7 o bgmode. Este script las revisa una por una y dice
cuales cambian, y cuanto.

CAMBIA != ES LA CAMARA
======================
Cambiar no prueba nada: el fundo estatico tambien cambia al pasar de una
escena de presentacion a otra. Por eso el script saca dos cosas:

1. Las columnas que cambian y en que rango.
2. La RELACION con lo que se ve. Eso no se puede hacer aqui porque hace falta
   medir las capturas, que es trabajo aparte. Lo que sale de este script es
   la lista de candidatos, ya filtrada de las 602 claves del PPU a las pocas
   que se mueven de verdad.

Y una pista de descarte importante: si el fondo de la pista fuera Mode 7 con la
matriz identidad, el fondo se dibujaria con los MISMOS mosaicos que las capas
normales. En la captura f2760 el cesped de fuera es liso, con franjas, no
mosaico. Eso apunta a que el cesped de fuera NO es Mode 7 sino una capa
normal, y por eso no se mueve con el Mode 7. En ese caso la pista entera se
mueve, no solo el fondo.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

BASE = Path(r'K:\Documents\Mesen2\LuaScriptData\m7probe')


def main():
    f = BASE / 'm7scroll.txt'
    if not f.exists():
        print('aun no esta m7scroll.txt')
        return
    lineas = f.read_text(encoding='utf-8', errors='replace').splitlines()

    # las claves estan entre "=== CLAVES..." y "=== VALORES..."
    i_ini = next((i for i, l in enumerate(lineas)
                  if l.startswith('frame')), None)
    if i_ini is None:
        print('no encuentro la cabecera')
        return
    claves = []
    j = i_ini + 1
    while j < len(lineas) and lineas[j] and not lineas[j].startswith('==='):
        claves.append(lineas[j].strip())
        j += 1
    while j < len(lineas) and not lineas[j].startswith('==='):
        j += 1

    filas = []
    for l in lineas[j:]:
        if not l or l.startswith('==='):
            continue
        p = l.split('\t')
        if len(p) == len(claves) + 1:
            filas.append(p)
    print(f'columnas: {len(claves)}   filas: {len(filas)}')
    print()

    print('=' * 78)
    print('1. QUE COLUMNAS CAMBIAN, Y CUANTO')
    print('=' * 78)
    print()
    print(f'  {"clave":34}{"distintos":>10}{"min":>10}{"max":>10}')
    print('  ' + '-' * 64)
    cambian = []
    for k, c in zip(claves, zip(*filas)):
        vals = [x for x in c if x not in ('?', 'true', 'false')]
        try:
            nums = np.array([float(x) for x in c if _esnum(x)])
        except Exception:
            nums = np.array([])
        distintos = len(set(c))
        if _esnum(c[0]):
            print(f'  {k:34}{distintos:>10}{nums.min():>10.0f}{nums.max():>10.0f}')
            if distintos > 1:
                cambian.append((k, c, nums))
        else:
            print(f'  {k:34}{distintos:>10}{"":>10}{"":>10}')

    print()
    print('=' * 78)
    print('2. LAS QUE CAMBIAN DE VERDAD (CANDIDATAS A LA CAMARA)')
    print('=' * 78)
    print()
    if not cambian:
        print('  NINGUNA columna numerica cambia. La camara no esta en el estado')
        print('  del PPU que Mesen2 expone.')
    else:
        print(f'  {len(cambian)} columnas cambian:')
        print()
        for k, c, nums in cambian:
            fr0 = filas[0][0]
            # en que frames cambia
            cambios = [i for i in range(1, len(c)) if c[i] != c[i - 1]]
            print(f'  --- {k}')
            print(f'      valores: {sorted(set(c), key=lambda x: (len(x), x))[:8]}')
            print(f'      cambia en {len(cambios)} de los saltos entre frames')
            if cambios:
                muestra = cambios[:6]
                print('      primeros cambios en los frames: ' +
                      ', '.join(filas[i][0] for i in muestra))
            print()

    print()
    print('=' * 78)
    print('3. ¿HAY ALGO QUE SE MUEVA A LA VEZ QUE LA PISTA?')
    print('=' * 78)
    print()
    print('  Para responder a esto hay que cruzar con las capturas. Lo que se')
    print('  puede decir aqui es otra cosa mas simple y mas util: si la pista se')
    print('  desplaza y NINGUNA de estas columnas cambia, entonces la pista no')
    print('  se esta moviendo de verdad y lo que se ve es otra cosa.')
    print()
    total_cambian = len(cambian)
    if total_cambian == 0:
        print('  -> NO CAMBA NADA. Conclusion importante: en el estado del PPU que')
        print('     expone Mesen2 no hay ningun registro de camara. La traslacion')
        print('     que medi en las capturas viene de otro sitio.')
    else:
        print(f'  -> {total_cambian} columnas cambian. Hay que ver cuales van')
        print('     justo cuando la pista se desplaza.')


def _esnum(s):
    try:
        float(s)
        return True
    except Exception:
        return False


if __name__ == '__main__':
    main()