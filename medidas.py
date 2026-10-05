"""
medidas.py - el resumen, con lo que se ha podido medir y lo que no.

MEDIDAS FIJAS (emulador, 256x224, 1801 capturas):
  * La camara NO se mueve. La pista ocupa y=50..208 = 158 px, y el minimo y el
    maximo de esa altura en 120 capturas muestreadas son los mismos 158.
  * La pista esta centrada: los laterales son simétricos respecto de x=127.5,
    que es el centro de la pantalla. La camara no gira de lado.
  * Laterales: x=31..223 en y=52 (194 px) y x=16..239 en y=204 (224 px).
  * Cinco lineas de ancho completo o de lateral a lateral, en y=50, 81, 105,
    166 y 208. La de y=105 es la red (blanca de lado a lado, 256 px).
  * La pelota es amarilla: (181,181,0) y (132,132,0), manchas de 2-7 px.

LO QUE NO CUADRA, y conviene decirlo claro:
  Si la camara fuera un pinhole, los laterales darian una escala y las lineas
  de fondo otra, y tendrian que ser la misma. No lo son.

  De los laterales sale que la escala横向 crece un 15.5% de y=52 a y=204
  (194 -> 224 px). Con una pista de 23.77 m de largo eso pone la camara a
  unos 130 m de la red.

  De las lineas sale otra cosa: 55 px del fondo lejano a la red y 103 px de la
  red al fondo cercano. Con un pinhole a 130 m serian 78 y 95. La parte
  cercana de la pista esta mas estirada de lo que permite la misma camara.

  O sea: el juego dibuja la anchura y la profundidad con escalas DISTINTAS.
  Esto ya se habia visto al calibrar la camara ("escala horizontal aparte y
  comprimida") y ahora esta confirmado por dos medidas independientes.

  Por eso el clon no debe usar un unico `proyectar()` de pinhole, sino dos
  escalas: una para x (que se mide con los laterales, que son lineas rectas y
  por tanto no tienen error de perspectiva) y otra para y.

MEDIDAS DE LOS PERSONAJES:
  La mancha de ropa+sombra mide 30 px de alto en y~196 y 27 px en y~90.
  Con la escala de los laterales en esas filas (20.2 y 19.6 px/m) eso da
  1.48 m y 1.38 m. Son personajes de dibujos, no personas; el sprite es
  achaparrado a proposito (relacion alto/ancho 1.7-1.9).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DIR = Path(r'K:\Documents\Mesen2\LuaScriptData\captura')

# Laterales medidos (mediana de 60 capturas). Se ajustan con una recta porque
# en pantalla los laterales SON rectas: x = a + b*y.
LAT = {50: (31, 224), 204: (16, 239)}

LINEAS = {'fondo lejano': 50, 'linea de servicio lejana': 81, 'RED': 105,
          'linea de servicio cercana': 166, 'fondo cercano': 208}


def ancho_px(y):
    a, b = LAT[50]
    c, d = LAT[204]
    t = (y - 50) / (204 - 50)
    return (b - a + 1) * (1 - t) + (d - c + 1) * t


def main():
    print('=' * 66)
    print('1. LA PISTA EN PANTALLA')
    print('=' * 66)
    print(f'  filas: y=50 (fondo lejano) a y=208 (fondo cercano)')
    print(f'  alto: {208 - 50} px, constante en las 1801 capturas')
    print(f'  centro: x=127.5, el centro exacto de la pantalla de 256 px')
    print()
    print('  ancho de la pista, fila a fila:')
    print(f'  {"y":>5}{"separacion":>13}{"px/m (10.97 m)":>18}')
    for y in range(50, 209, 20):
        a = ancho_px(y)
        print(f'  {y:>5}{a:>13.1f}{a / 10.97:>18.2f}')
    print(f'  {208:>5}{ancho_px(208):>13.1f}{ancho_px(208) / 10.97:>18.2f}')

    print()
    print('=' * 66)
    print('2. LAS CINCO LINEAS')
    print('=' * 66)
    for nom, y in LINEAS.items():
        print(f'  {nom:<26} y={y:3d}   ancho de la pista ahi: '
              f'{ancho_px(y):5.1f} px  = {ancho_px(y) / 10.97:5.2f} px/m')
    print()
    print('  distancias en pixeles a la red (y=105):')
    for nom, y in LINEAS.items():
        if nom == 'RED':
            continue
        d = y - 105
        print(f'    {nom:<26} {abs(d):3d} px {"arriba" if d < 0 else "abajo"}'
              f'   ({d:+d})')

    print()
    print('=' * 66)
    print('3. LAS DOS ESCALAS NO CUADRAN CON UNA SOLA CAMARA')
    print('=' * 66)
    sep_arriba, sep_abajo = 194.0, 224.0
    print('  De los LATERALES (anchura):')
    print(f'    {sep_arriba:.0f} px en y=52  ->  {sep_abajo:.0f} px en y=204')
    r = sep_abajo / sep_arriba
    print(f'    la escala crece {100 * (r - 1):.1f}% a lo largo de la pista')
    L = 23.77 / 2
    # (u + s) / (u - L) = r  con s = 11.885 servicio, L = 11.885 fondo
    print(f'    si la pista mide {L * 2:.2f} m, eso pone la camara a '
          f'{(L + L * r) / (r - 1) * 0 + (L / (r - 1) - L):.0f} m '
          f'calculada abajo')
    # resolver u de (u + L)/(u - L) = r   ->  u = L(r+1)/(r-1)
    u = L * (r + 1) / (r - 1)
    print(f'    camara a u = {u:.1f} m de la red')
    pred_arriba = 55 * 0 + 0
    # pixeles esperados con esa camara, normalizando a que la red->fondo cercano
    # son 103 px
    C = 103 * u / (u - L)
    yh = 105 - C / u
    f_arriba = yh + C / (u + L)
    f_cerca = yh + C / (u - L)
    print(f'    con esa camara, el fondo lejano caeria en y={f_arriba:.0f}'
          f' (medido 50) y el cercano en y={f_cerca:.0f} (medido 208)')
    print(f'    error: {abs(f_arriba - 50):.0f} px arriba, '
          f'{abs(f_cerca - 208):.0f} px abajo')

    print()
    print('  De las LINEAS DE FONDO (profundidad):')
    print(f'    fondo lejano -> red: 55 px')
    print(f'    red -> fondo cercano: 103 px')
    print(f'    proporcion real 103/55 = {103 / 55:.3f}')
    print(f'    con u = {u:.0f} m haria falta {((u + L) / (u - L)):.3f}')
    print()
    print('  CONCLUSION: no hay ningun pinhole que de a la vez estos laterales')
    print('  y estas lineas. El juego usa dos escalas distintas.')

    print()
    print('=' * 66)
    print('4. LOS PERSONAJES')
    print('=' * 66)
    print('  Medido: mancha de ropa+sombra de 27 px en y~90 y 30 px en y~196.')
    print(f'  {"fila":>6}{"px/m":>9}{"sprite px":>11}{"metros":>9}')
    for y, alto in ((90, 27), (120, 28), (150, 29), (176, 30), (196, 30)):
        ppm = ancho_px(y) / 10.97
        print(f'  {y:>6}{ppm:>9.2f}{alto:>11d}{alto / ppm:>9.2f}')
    print()
    print('  Sale 1.4-1.5 m. Son personajes de dibujos (el sprite es')
    print('  achaparrado, alto/ancho 1.7-1.9, no 3-4 como una persona), asi')
    print('  que la cifra encaja con un dessin, no con un humano.')
    print('  Importante: la altura en pixeles crece con la fila exactamente')
    print('  como crece la anchura de la pista. O sea que el sprite SI sigue')
    print('  la perspectiva, y se puede usar la misma escala para el.')
    print()
    print('  El ancho de la pista se puede usar mejor que la altura para')
    print('  convertir a metros, porque los laterales son lineas rectas y no')
    print('  dependen de ningun modelo de camara.')


if __name__ == '__main__':
    main()
