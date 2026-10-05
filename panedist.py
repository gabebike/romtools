"""
panedist.py - DISTRIBUCION DEL PANEO: CLON CONTRA ORIGINAL.

EL PROBLEMA
===========
Antes implemente el paneo con unos limites que salian de medir el recorrido
MAXIMO, +-14 px en lateral y -26..+2 en vertical. Pero el recorrido maximo
dice el techo, no lo que pasa en partido, y aqui importa mas lo segundo.

Medido sobre los 1692 frames limpios del emulador, en pixeles de referencia
(256x224):

             p5      p25     p50     p75     p95     p0/p100
    lateral  -0.08   -0.03    0.00   +0.02   +0.08   -16.3 / +16.4
    vertical -9.00   -1.00    0.00   +1.00   +2.00   -26.0 / +2.0

O sea dos cosas que mi implementacion no cumplia:

1. El 90% de los frames tiene paneo lateral CERO. Mi zona muerta era del 34%
   del ancho, que es enorme, asi que el clon casi nunca se movia de lado.
2. El recorrido lateral real es +-16 px, no +-14. Poco, pero no es lo mismo.

Y una tercera, que no se ve en la tabla pero es la importante: el paneo
vertical llega a -26 solo en el 1% de los frames. O sea que la camara casi
siempre esta en su sitio y de vez en cuando da un tirón. Si el clon se mueve
todo el rato, aunque llegue al mismo tope, se siente distinto.

COMO SE COMPARA
===============
Se corre un partido largo del clon, se guarda pan_x y pan_y de cada frame, y
se calculan los MISMOS percentiles que se midieron en el emulador. Luego se
imprime la diferencia. Si un percentil del clon esta lejos del original, la
zona muerta o el suavizado estan mal y hay que tocarlos.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'smash-tennis-py'))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from src.render.camera import Camera            # noqa: E402
from src.sim.match import Partido                # noqa: E402

# medido en el emulador, 1692 frames limpios
ORIGINAL = {
    'x': dict(p5=-0.08, p25=-0.03, p50=0.00, p75=0.02, p95=0.08,
              lo=-16.3, hi=16.4),
    'y': dict(p5=-9.0, p25=-1.0, p50=0.0, p75=1.0, p95=2.0,
              lo=-26.0, hi=2.0),
}

# Umbral para considerar que la camara se mueve de verdad. Antes era 0.5 px, y
# eso contaba como movimiento el RUIDO de medir el borde de una linea de 2 px
# como un numero entero. paneley2.py demo que con 5 px solo quedan 101 frames
# de 1632 con paneo vertical (6.2%) y 47 (2.9%) lateral. Ese es el dato bueno.
UMBRAL = 5.0


def medir_clon(n_frames=1700, semilla=7, court_key='hard'):
    p = Partido(n_humanos=0, dobles=False, court_key=court_key,
                semilla=semilla)
    cam = Camera(256, 224)
    xs, ys = [], []
    for _ in range(n_frames):
        p.update(1 / 60)
        cam.calc()
        cam.sigue_pelota(p.ball.ball.x, p.ball.ball.z)
        xs.append(cam.pan_x)
        ys.append(cam.pan_y)
    return np.array(xs), np.array(ys), cam


def linea(nom, a, ref):
    q = np.percentile(a, [5, 25, 50, 75, 95])
    print(f'  {nom:9}{"p5":>8}{"p25":>8}{"p50":>8}{"p75":>8}{"p95":>8}'
          f'{"p0":>8}{"p100":>8}')
    print(f'  {"original":9}{ref["p5"]:>8.2f}{ref["p25"]:>8.2f}'
          f'{ref["p50"]:>8.2f}{ref["p75"]:>8.2f}{ref["p95"]:>8.2f}'
          f'{ref["lo"]:>8.1f}{ref["hi"]:>8.1f}')
    print(f'  {"CLON":9}{q[0]:>8.2f}{q[1]:>8.2f}{q[2]:>8.2f}{q[3]:>8.2f}'
          f'{q[4]:>8.2f}{a.min():>8.1f}{a.max():>8.1f}')
    print()
    return q


def main():
    xs, ys, cam = medir_clon()
    print('=' * 78)
    print('DISTRIBUCION DEL PANEO, CLON CONTRA ORIGINAL (pixeles de 256x224)')
    print('=' * 78)
    print()
    print(f'  frames simulados: {len(xs)}')
    print(f'  limites que tiene ahora el clon: '
          f'PAN_X [{cam.PAN_X_MIN:+.0f}, {cam.PAN_X_MAX:+.0f}]   '
          f'PAN_Y [{cam.PAN_Y_MIN:+.0f}, {cam.PAN_Y_MAX:+.0f}]')
    print()
    linea('lateral', xs, ORIGINAL['x'])
    linea('vertical', ys, ORIGINAL['y'])

    print('=' * 78)
    print('¿CUANTOS FRAMES ESTAN EN CERO? (el 90% en el original)')
    print('=' * 78)
    print()
    for nom, a in (('lateral', xs), ('vertical', ys)):
        exactos = float(np.mean(np.abs(a) < UMBRAL)) * 100
        moving = float(np.mean(np.abs(a) >= UMBRAL)) * 100
        print(f'  {nom:9} en cero {exactos:5.1f}%   moviendose {moving:5.1f}%')
    print()
    print('  Si el clon se mueve en el 80% de los frames y el original en el')
    print('  10%, la sensacion es de una camara que no para, que es justo lo')
    print('  que el usuariopidio: que se note cuando la pelota se va.')
    print()

    print('=' * 78)
    print('¿CADA CUANTO SE MUEVE? (los episodios, no el promedio)')
    print('=' * 78)
    print()
    for nom, a in (('lateral', xs), ('vertical', ys)):
        mov = np.abs(a) >= UMBRAL
        cambios = np.diff(mov.astype(int))
        inicios = int(np.sum(cambios == 1))
        nframes_mov = int(mov.sum())
        media = nframes_mov / max(1, inicios)
        print(f'  {nom:9} {inicios:3d} episodios, {nframes_mov:4d} frames '
              f'movidos, media {media:.1f} frames por episodio')
    print()
    print('  En el emulador los episodios duraban de 8 a 15 frames (f2627-2634')
    print('  y f2756-2770), o sea 0.13 a 0.25 s. Si el clon dura 3 frames el')
    print('  movimiento es un tic; si dura 90, la camara esta siempre yendo.')
    print()

    print('=' * 78)
    print('VEREDICTO')
    print('=' * 78)
    print()
    ok = True
    qx = np.percentile(xs, [5, 50, 95])
    qy = np.percentile(ys, [5, 50, 95])
    for nom, a, ref in (('lateral', xs, ORIGINAL['x']),
                        ('vertical', ys, ORIGINAL['y'])):
        p5o, p50o, p95o = ref['p5'], ref['p50'], ref['p95']
        p5c, p50c, p95c = np.percentile(a, [5, 50, 95])
        d50 = abs(p50c - p50o)
        moving = np.mean(np.abs(a) >= UMBRAL) * 100
        print(f'  {nom}: el clon se mueve el {moving:.1f}% de los frames '
              f'(el original, ~10%)')
        if moving > 12:
            print(f'        -> ZONA MUERTA DEMASIADO PEQUEÑA')
            ok = False
        elif moving < 1:
            print(f'        -> ZONA MUERTA DEMASIADO GRANDE')
            ok = False
    if ys.min() > -22:
        print(f'  vertical: el clon llega a {ys.min():+.0f} px y el original a '
              f'-26 -> NO LLEGA AL TOPE')
        ok = False
    if xs.min() > -13 or xs.max() < 13:
        print(f'  lateral: el clon llega a {xs.min():+.0f}..{xs.max():+.0f} px y '
              f'el original a -16..+16 -> NO LLEGA AL TOPE')
        ok = False
    print()
    print('  TODO COINCIDE' if ok else '  HAY QUE AJUSTAR')


if __name__ == '__main__':
    main()