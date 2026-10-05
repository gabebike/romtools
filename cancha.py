"""
cancha.py - LA CANTA DEL ORIGINAL, MEDIDA CON EXACTITUD DE TRAMOS.

QUE SE VE Y QUE PIDE EL USUARIO
===============================
"el trapezoide esta mas marcado" y "las lineas horizontales de ambas canchas
terminan antes los dibujos".

Las dos cosas son medidas, no impresiones. Este script no mira "la fila mas
blanca": recorre cada fila y saca los TRAMOS de linea que hay en ella, con su
x inicial y su x final. Con eso se ve exactamente donde empieza y donde acaba
cada linea, que es lo que hace falta para dibujarla igual.

POR QUE TRAMOS Y NO "HAY UNA LINEA AQUI"
========================================
Porque si solo se detectan filas, se pierde lo que el usuario acaba de
apuntar: que las lineas tienen Beginning y fin. Y para eso hay que medir los
extremos, no la existencia.

Y ADEMAS
========
Que el trapezoide este "mas marcado" se nota en los STMAS: la separacion entre
laterales en la fila de arriba y en la de abajo. Si el clon las pinta mas
juntas de lo que son, el trapezoide sale menos marcado. Midiendo la separacion
en CADA fila se saca la ley real, no dos puntos sueltos.

LO QUE SE MIDE
==============
    las lineas horizontales: fila, x inicial, x final, longitud, y cuantos
    tramos hay en la fila (si hay mas de uno, la linea es discontinua)
    los laterales: la x del borde en cada fila, para el，画 de las rectas
    el fondo: donde empieza y donde acaba la pista en vertical
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

ORIG = Path(__file__).resolve().parent / 'orig400.png'


def tramos(mascara: np.ndarray, minimo=3):
    """Tramos de True de una fila, como [(inicio, fin_excluido), ...]."""
    idx = np.nonzero(mascara)[0]
    if len(idx) == 0:
        return []
    out = []
    ini = idx[0]
    prev = idx[0]
    for x in idx[1:]:
        if x - prev > 2:
            out.append((int(ini), int(prev) + 1))
            ini = x
        prev = x
    out.append((int(ini), int(prev) + 1))
    return [(a, b) for a, b in out if b - a >= minimo]


def main():
    if not ORIG.exists():
        print('falta orig400.png')
        return
    img = np.asarray(Image.open(ORIG).convert('RGB'))
    H, W = img.shape[:2]
    print(f'imagen: {W} x {H}')
    print()

    # La mascara de "linea": las lineas de la pista son casi blancas, el cesped
    # y los fondos son oscuros o de color. Se usa min(r,g,b) alto.
    mn = img.min(axis=2)
    print('histograma de min(r,g,b) (para elegir el umbral sin inventarlo):')
    h, _ = np.histogram(mn, bins=[0, 60, 100, 120, 140, 160, 180, 200, 220, 256])
    for i, n in enumerate(h):
        if n:
            bins = [0, 60, 100, 120, 140, 160, 180, 200, 220, 256]
            print(f'  {bins[i]:>4}-{bins[i+1]:>4}: {n:>7} px')
    print()

    UMB = 150
    m = mn >= UMB

    print('=' * 78)
    print('1. LAS LINEAS HORIZONTALES, TRAMO A TRAMO')
    print('=' * 78)
    print()
    print(f'  umbral min(r,g,b) >= {UMB}')
    print()
    print(f'  {"fila":>5}{"n tramos":>10}{"  cada tramo (x1..x2)":>44}{"separacion":>13}')
    print('  ' + '-' * 72)
    lineas = []
    for y in range(H):
        t = tramos(m[y])
        largo = sum(b - a for a, b in t)
        if largo < W * 0.25:
            continue
        desc = ' '.join(f'{a}..{b}' for a, b in t)
        # separacion: entre el primer y el ultimo pixel de linea de la fila
        sep = t[-1][1] - t[0][0]
        lineas.append((y, t, largo, sep))
        print(f'  {y:>5}{len(t):>10}  {desc:>44}{sep:>13}')

    print()
    print('=' * 78)
    print('2. DONDE TERMINAN LAS LINEAS')
    print('=' * 78)
    print()
    if lineas:
        for y, t, largo, sep in lineas:
            print(f'  fila {y:>3}: de x={t[0][0]:>3} a x={t[-1][1] - 1:>3}'
                  f'   (de 0 a {img.shape[1] - 1})')
            if len(t) > 1:
                huecos = [t[k + 1][0] - t[k][1] for k in range(len(t) - 1)]
                print(f'          {len(t)} tramos, huecos de '
                      f'{min(huecos)} a {max(huecos)} px')
    print()

    print('=' * 78)
    print('3. EL TRAPECIOIDE: SEPARACION EN CADA FILA')
    print('=' * 78)
    print()
    print('   Esto es lo que dice si el trapezoide esta mas o menos marcado.')
    print('   En cada fila se mide la separacion del primer al ultimo pixel')
    print('   de linea, que es el ancho de la pista ahi.')
    print()
    print(f'  {"fila":>6}{"separacion":>13}{"corte":>9}')
    print('  ' + '-' * 28)
    for y in range(0, H, 4):
        t = tramos(m[y], minimo=2)
        if len(t) < 1:
            continue
        ancho = sum(b - a for a, b in t)
        if ancho < W * 0.3:
            continue
        sep = t[-1][1] - t[0][0]
        print(f'  {y:>6}{sep:>13}{sep / 224.0:>9.3f}')
    print()

    print('=' * 78)
    print('4. LOS LATERALES, PUNTO A PUNTO')
    print('=' * 78)
    print()
    print('   Los laterales son las rectas inclinadas. En cada fila se busca el')
    print('   borde izquierdo y el derecho de la pista, y se imprime la x.')
    print()
    print(f'  {"fila":>6}{"x izquierda":>14}{"x derecha":>12}{"separacion":>13}')
    print('  ' + '-' * 45)
    for y in range(0, H, 8):
        t = tramos(m[y], minimo=1)
        if len(t) < 2:
            continue
        izq, der = t[0][0], t[-1][1] - 1
        if der - izq < W * 0.3:
            continue
        print(f'  {y:>6}{izq:>14}{der:>12}{der - izq:>13}')
    print()


if __name__ == '__main__':
    main()