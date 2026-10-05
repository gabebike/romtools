"""
colores.py - LA PALETA REAL DEL ORIGINAL, PARA QUE EL CLON NO LA INVENTE.

POR QUE
=======
Comparando el clon con el original, el porcentaje de pixeles que coinciden es
del 0%: no porque la geometria este mal, sino porque el clon pinta las lineas
en blanco y el original las pinta en (148,148,165). Un solo color mal anula
toda la comparacion pixel a pixel.

Y hay un problema mayor: la pista del frame que estoy mirando es azul
(49,82,123), y mi paleta tiene ocho pistas, ninguna con ese azul. O sea que la
pista que se esta midiendo no es ninguna de las que el clon sabe pintar. Eso hay
que averiguarlo antes de tocar nada, porque si no se cambia el color de la pista
equivocada.

LO QUE HACE ESTE SCRIPT
=======================
1. Lista los colores del frame original por peso, con su porcentaje.
2. Cuantifica cada region de la imagen (dentro de pista, fuera, linea, cesped
   de alrededor) y da el color dominante de cada una.
3. Compara con la paleta del clon y dice que pista se parece mas y cuanto se
   parece.
4. Dice el codigo de color exacto de las lineas, que es lo que hay que poner.

REGION POR REGION, Y POR QUE HAY QUE SEPARARLAS
===============================================
En un frame hay mas cosas que la pista: el cesped de alrededor, el fondo lejano,
los jugadores, la bola, el marcador. Si se saca el color dominante de toda la
imagen sale una mezcla que no es el color de nada. Por eso se mascaran las
regiones por separado.
"""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

AQUI = Path(__file__).resolve().parent
ORIG = AQUI / 'orig400.png'
COURT_PY = (AQUI.parent / 'smash-tennis-py' / 'src' / 'sim' / 'court.py')

# la paleta del clon, leida de court.py
import re                                        # noqa: E402

PALETA = {}


def cargar_paleta():
    t = COURT_PY.read_text(encoding='utf-8')
    pat = (r"'([a-z]+)':\s*dict\(dentro=\((\d+),\s*(\d+),\s*(\d+)\),"
           r"\s*out=\((\d+),\s*(\d+),\s*(\d+)\),"
           r"\s*linea=\((\d+),\s*(\d+),\s*(\d+)\)\)")
    for m in re.finditer(pat, t):
        g = m.groups()
        PALETA[g[0]] = dict(
            dentro=tuple(int(g[i]) for i in (1, 2, 3)),
            out=tuple(int(g[i]) for i in (4, 5, 6)),
            linea=tuple(int(g[i]) for i in (7, 8, 9)),
        )


def dominantes(img, mascara=None, n=8):
    cols = img[mascara] if mascara is not None else img.reshape(-1, 3)
    if len(cols) == 0:
        return []
    c = Counter(map(tuple, cols.tolist()))
    total = len(cols)
    return [(k, v, v / total * 100) for k, v in c.most_common(n)]


def main():
    cargar_paleta()
    img = np.asarray(Image.open(ORIG).convert('RGB'))
    H, W = img.shape[:2]

    print('=' * 78)
    print('1. LOS COLORES DEL FRAME, POR PESO')
    print('=' * 78)
    print()
    for col, n, pc in dominantes(img, n=14):
        marca = ''
        for k, p in PALETA.items():
            for campo, v in p.items():
                if v == col:
                    marca = f'   <-- {k}.{campo}'
        print(f'  {str(col):>20}  {n:>7} px  {pc:>5.2f}%{marca}')
    print()

    print('=' * 78)
    print('2. COLOR POR REGION')
    print('=' * 78)
    print()

    # las lineas: el color (148,148,165) y sus vecinos
    d = np.abs(img.astype(int) - np.array([148, 148, 165])).sum(axis=2)
    lineas = d <= 24
    print(f'  pixeles del color (148,148,165) +-24: {lineas.sum()}')
    print(f'  su color dominante exacto: {dominantes(img, lineas, 3)}')
    print()

    # dentro de la pista: entre y=124 y y=200, lejos de las lineas
    dentro = np.zeros((H, W), bool)
    dentro[124:201, 30:224] = True
    dentro &= ~lineas
    print('  DENTRO DE LA PISTA (y=124..200, sin lineas):')
    for col, n, pc in dominantes(img, dentro, 5):
        print(f'    {str(col):>20}  {pc:>5.2f}%')
    print()

    # fuera de la pista: por encima del fondo lejano y por debajo del cercano
    fuera = np.zeros((H, W), bool)
    fuera[0:44, :] = True
    fuera[209:, :] = True
    fuera &= ~lineas
    print('  FUERA DE LA PISTA (y<44 y y>209):')
    for col, n, pc in dominantes(img, fuera, 5):
        print(f'    {str(col):>20}  {pc:>5.2f}%')
    print()

    print('=' * 78)
    print('3. CUAL ES MI PALETA, Y CUAL SE PARECE A ESTA')
    print('=' * 78)
    print()
    # el color de dentro medido
    dom_dentro = dominantes(img, dentro, 1)
    if not dom_dentro:
        print('  no se pudo medir el interior')
        return
    objetivo = dom_dentro[0][0]
    print(f'  el interior de esta pista es {objetivo}')
    print()
    print(f'  {"pista":>10}{"dentro":>20}{"distancia":>11}'
          f'{"out":>20}{"dist":>7}{"linea":>20}')
    print('  ' + '-' * 84)
    res = []
    for k, p in PALETA.items():
        dd = sum((objetivo[i] - p['dentro'][i]) ** 2 for i in range(3)) ** 0.5
        do = sum((objetivo[i] - p['out'][i]) ** 2 for i in range(3)) ** 0.5
        res.append((dd, k, p, do))
    res.sort()
    for dd, k, p, do in res:
        print(f'  {k:>10}{str(p["dentro"]):>20}{dd:>11.1f}'
              f'{str(p["out"]):>20}{do:>7.1f}{str(p["linea"]):>20}')
    print()
    mejor = res[0]
    print(f'  la mas parecida es "{mejor[1]}" a {mejor[0]:.1f} de distancia.')
    if mejor[0] > 12:
        print()
        print(f'  O sea que NINGUNA de mis ocho pistas es esta. La distancia de')
        print(f'  {mejor[0]:.1f} significa que los canales estan lejos, no en un')
        print(f'  tono. Faltaria la pista, o es otro场地 con la paleta cambiada.')
    print()

    print('=' * 78)
    print('4. LO QUE HAY QUE PONER PARA QUE COINCIDA ESTE FRAME')
    print('=' * 78)
    print()
    print(f'  linea   {dominantes(img, lineas, 1)[0][0]}')
    print(f'  dentro  {objetivo}')
    if mejor[1] and mejor[0] <= 12:
        print(f'  fuera   {mejor[2]["out"]}')
    else:
        print('  fuera   (sin dato fiable)')
    print()
    print('  La linea es lo primero que hay que arreglar: es lo que hace que el')
    print('  porcentaje de coincidencia sea 0% aunque la geometria este bien.')


if __name__ == '__main__':
    main()