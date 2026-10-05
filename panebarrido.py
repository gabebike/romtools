"""
panebarrido.py - AJUSTAR LA ZONA MUERTA Y EL SUAVIZADO, MEDIDO.

POR QUE UN BARRIDO Y NO A OJOS
==============================
panedist.py dice que el clon se mueve el 28.9% de los frames en vertical
cuando el original se mueve el 6.2%, y que los episodios duran 45 frames
cuando los del original duran 13. Los dos numeros se controlan con dos
parametros: el tamano de la zona muerta (que decide cada cuanto se dispara) y
el suavizado (que decide cuanto dura el movimiento).

Adivinar esos dos a ojo esitechexactly lo que me salio mal antes: puse
0.34 y 0.22 sin medir, y el resultado fue una camara que no paraba.

LO QUE HACE ESTE
================
Prueba las combinaciones de (zona vertical, zona lateral, suavizado) y puntua
cada una contra lo medido en el emulador:

    frecuencia vertical   objetivo  6.2%
    frecuencia lateral    objetivo  2.9%
    duracion de episodio  objetivo 13 frames (mediana)
    tope vertical         objetivo -26 px

El puntaje es la suma de errores relativos. La mejor combinacion es la que se
imprime al final, con los numeros que hay que poner en camera.py.

AVISO HONESTO
=============
El clon no juega igual que el original: su fisica y su IA son distintas, asi
que sus rallies tienen otra duracion y otra forma. Por eso el barrido ajusta
la FRECUENCIA y el TOPE, que son cosas que dependen de la camara, y no
pretende que los episodios caigan exactamente en 13 frames. Eso ultimo se
compara en panedist.py y se acepta la diferencia.
"""
from __future__ import annotations

import os
import sys
from itertools import product
from pathlib import Path

import numpy as np

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'smash-tennis-py'))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from src.render.camera import Camera      # noqa: E402
from src.sim.match import Partido          # noqa: E402

UMBRAL = 5.0
OBJ_FX, OBJ_FY = 0.029, 0.062       # frecuencias medidas en el emulador
OBJ_TOPE_Y = -26.0
OBJ_DUR = 13.0


def medir(zona_x, zona_y, suav, n=1700, semilla=7):
    p = Partido(n_humanos=0, dobles=False, court_key='hard', semilla=semilla)
    cam = Camera(256, 224)
    cam.ZONA_X_FRAC = zona_x
    cam.ZONA_Y_FRAC = zona_y
    cam.SUAV = suav
    xs, ys = [], []
    for _ in range(n):
        p.update(1 / 60)
        cam.calc()
        cam.sigue_pelota(p.ball.ball.x, p.ball.ball.z)
        xs.append(cam.pan_x)
        ys.append(cam.pan_y)
    return np.array(xs), np.array(ys)


def estadisticas(a):
    mov = np.abs(a) >= UMBRAL
    frec = float(mov.mean())
    cambios = np.diff(mov.astype(int))
    ini = list(np.nonzero(cambios == 1)[0] + 1)
    fin = list(np.nonzero(cambios == -1)[0] + 1)
    if mov[0]:
        ini.insert(0, 0)
    if mov[-1]:
        fin.append(len(mov) - 1)
    dur = [b - a2 + 1 for a2, b in zip(ini, fin)] or [0]
    return frec, float(np.median(dur)), float(a.min()), float(a.max())


def main():
    print('=' * 78)
    print('BARRIDO DE LA ZONA MUERTA Y EL SUAVIZADO')
    print('=' * 78)
    print()
    print(f'  objetivos: frec. vertical {OBJ_FY * 100:.1f}%, lateral '
          f'{OBJ_FX * 100:.1f}%, tope y {OBJ_TOPE_Y:.0f} px, '
          f'episodio {OBJ_DUR:.0f} frames')
    print()
    print(' 瀀 probando 5 zonas verticales x 4 laterales x 3 suavizados...')
    print()

    resultados = []
    for zy, zx, sv in product((0.20, 0.28, 0.34, 0.40, 0.46),
                              (0.20, 0.26, 0.32, 0.38),
                              (0.24, 0.35, 0.45)):
        xs, ys = medir(zx, zy, sv)
        fx, dx_, xmin, xmax = estadisticas(xs)
        fy, dy_, ymin, ymax = estadisticas(ys)
        # puntaje: errores relativos, con pesos
        e = (abs(fy - OBJ_FY) / OBJ_FY * 3.0
             + abs(fx - OBJ_FX) / OBJ_FX * 2.0
             + abs(dy_ - OBJ_DUR) / OBJ_DUR
             + abs(ymin - OBJ_TOPE_Y) / abs(OBJ_TOPE_Y))
        resultados.append((e, zx, zy, sv, fx, dx_, xmin, fy, dy_, ymin))
    resultados.sort(key=lambda r: r[0])

    print(f'  {"puntaje":>9}{"zona x":>9}{"zona y":>9}{"suav":>7}'
          f'{"frec x":>9}{"dur x":>8}{"tope x":>9}'
          f'{"frec y":>9}{"dur y":>8}{"tope y":>9}')
    print('  ' + '-' * 92)
    for e, zx, zy, sv, fx, dx_, xmin, fy, dy_, ymin in resultados[:14]:
        print(f'  {e:>9.3f}{zx:>9.2f}{zy:>9.2f}{sv:>7.2f}'
              f'{fx * 100:>8.1f}%{dx_:>8.0f}{xmin:>9.1f}'
              f'{fy * 100:>8.1f}%{dy_:>8.0f}{ymin:>9.1f}')
    print()

    e, zx, zy, sv, fx, dx_, xmin, fy, dy_, ymin = resultados[0]
    print('=' * 78)
    print('LA MEJOR COMBINACION')
    print('=' * 78)
    print()
    print(f'    ZONA_X_FRAC = {zx}')
    print(f'    ZONA_Y_FRAC = {zy}')
    print(f'    SUAV        = {sv}')
    print()
    print(f'    frec. lateral  {fx * 100:5.1f}%   (el original {OBJ_FX * 100:.1f}%)'
          f'   tope {xmin:+.1f} px   (el original -16.3)')
    print(f'    frec. vertical {fy * 100:5.1f}%   (el original {OBJ_FY * 100:.1f}%)'
          f'   tope {ymin:+.1f} px   (el original {OBJ_TOPE_Y:.0f})')
    print(f'    duracion de episodio: lateral {dx_:.0f}, vertical {dy_:.0f} '
          f'frames (el original 13)')
    print()
    print('  Si la duracion de los episodios se queda lejos de 13, eso es lo')
    print('  que se espera: los rallies del clon no son los del original. Lo')
    print('  que importa es la FRECUENCIA y el TOPE, que son de la camara.')


if __name__ == '__main__':
    main()