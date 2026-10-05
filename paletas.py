"""
paletas.py - MEDIR LA PALETA DE CADA PISTA DEL ORIGINAL.

POR QUE
=======
El clon pinta la pista dura de VERDE (107,156,132) y la del original es AZUL.
Eso no es un tono mal puesto, es la pista equivocada: el color del cesped.

Y no se puede arreglar a ojo, porque hay ocho pistas y no se sabe cual es cual
sin medir. Ademas el juego usa TRAMADO: dentro de la pista hay dos tonos, uno
al 87% y otro al 7%, que es la trama de SNES. El que se pone como color base
tiene que ser el mayoritario, y el tramado se dibuja aparte si se quiere que
se parezca de verdad.

LO QUE HACE
===========
Mide el color dominante dentro y fuera de la pista en varios frames de las dos
pistas que hay guardadas:

    azul    K:\Documents\Mesen2\LuaScriptData\captura  (el frame t00400)
    verde   K:\Documents\Mesen2\LuaScriptData\captura  (f3000, f3500, ...)

Y las compara con la paleta del clon para decir cual de las ocho claves
corresponde a cada una.

PARA MEDIR EL INTERIOR HAY QUE CUIDARSE
=======================================
Si se saca el color de toda la imagen sale una mezcla. Y si se saca el color de
una franja donde hay jugadores, sale el color del jugador. Por eso:
  - solo se mide en las filas 124..200, que son pista sin red
  - se descartan los pixeles que son linea
  - se cogen SOLO las filas donde no hay ningun sprite (se comprueba que la
    fila sea casi toda del mismo color)
"""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

CAPTURA = Path(r'K:\Documents\Mesen2\LuaScriptData\captura')
PROBE = Path(r'K:\Documents\Mesen2\LuaScriptData\m7probe')
AQUI = Path(__file__).resolve().parent


def color_interior(img, linea_rgb=None, tol=30):
    H, W = img.shape[:2]
    if linea_rgb is not None:
        d = np.abs(img.astype(int) - np.array(linea_rgb)).sum(axis=2)
        m = d > tol
    else:
        m = np.all(img >= 250, axis=2)
        m = ~m
    acc = Counter()
    for y in range(124, min(200, H)):
        fila = img[y]
        sel = m[y]
        if sel.sum() < 60:
            continue
        vals = fila[sel]
        c = Counter(map(tuple, vals.tolist()))
        col, n = c.most_common(1)[0]
        if n < 60:
            continue
        # la fila tiene que ser casi monocroma: si no, hay un sprite encima
        if n / sel.sum() < 0.80:
            continue
        acc[col] += n
    if not acc:
        return None, None, 0
    total = sum(acc.values())
    (col, n) = acc.most_common(1)[0]
    segundo = acc.most_common(2)[1] if len(acc) > 1 else None
    return col, segundo, n / total * 100


def medir_exterior(img, linea_rgb=None, tol=30):
    H, W = img.shape[:2]
    if linea_rgb is not None:
        d = np.abs(img.astype(int) - np.array(linea_rgb)).sum(axis=2)
        m = d > tol
    else:
        m = ~np.all(img >= 250, axis=2)
    filas = []
    for y in list(range(0, 44)) + list(range(210, H)):
        if y >= H:
            continue
        vals = img[y][m[y]]
        if vals.shape[0] < 100:
            continue
        c = Counter(map(tuple, vals.tolist()))
        col, n = c.most_common(1)[0]
        if n / max(1, vals.shape[0]) < 0.75:
            continue
        filas.append(col)
    if not filas:
        return None
    return Counter(filas).most_common(1)[0][0]


def linea_de(img):
    """El color de linea mas frecuente entre los claros."""
    H, W = img.shape[:2]
    acc = Counter()
    for y in range(124, min(200, H)):
        fila = img[y]
        claros = fila[fila.min(axis=1) >= 150]
        if claros.shape[0] > 200:
            acc[Counter(map(tuple, claros.tolist())).most_common(1)[0][0]] += 1
    if not acc:
        return None
    return acc.most_common(1)[0][0]


def main():
    print('=' * 78)
    print('1. LA PISTA AZUL (el frame t00400 con el que estoy trabajando)')
    print('=' * 78)
    print()
    p = PROBE / 't00400.png'
    img = np.asarray(Image.open(p).convert('RGB'))
    lin = linea_de(img)
    print(f'  linea: {lin}')
    d, d2, pc = color_interior(img, lin)
    print(f'  dentro: {d}   ({pc:.1f}% de las filas medidas)')
    print(f'         tramado: {d2}')
    print(f'  fuera:  {medir_exterior(img, lin)}')
    print()

    print('=' * 78)
    print('2. LA PISTA VERDE (carpeta captura)')
    print('=' * 78)
    print()
    for nom in ('f3000', 'f3500', 'f4000', 'f300.png'):
        q = CAPTURA / (nom + '.png')
        if not q.exists():
            continue
        im = np.asarray(Image.open(q).convert('RGB'))
        l = linea_de(im)
        dd, d2, pc = color_interior(im, l)
        ext = medir_exterior(im, l)
        print(f'  {nom}:  linea {l}')
        print(f'          dentro {dd}  ({pc:.0f}%)  tramado {d2}')
        print(f'          fuera  {ext}')
    print()

    print('=' * 78)
    print('3. LA PALETA DEL CLON')
    print('=' * 78)
    print()
    import re
    t = (AQUI.parent / 'smash-tennis-py' / 'src' / 'render'
         / 'sprites.py').read_text(encoding='utf-8')
    i = t.find('COLORES')
    print('  ' + t[i:i + 900].split('}')[0].replace('\n', '\n  '))
    print()


if __name__ == '__main__':
    main()