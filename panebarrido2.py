"""
panebarrido2.py - AJUSTE FINAL DE LOS BORDES DE LA CAMARA.

PARA QUE ESTE SEGUNDO BARRIDO
=============================
panebarrido.py barro la ZONA MUERTA CENTRADA y demostro que no puede servir:
con la zona justa para disparar el 6% de las veces, el tope eran -4,9 px y no
-26. Eso obligo a cambiar el modelo a un BORDE con ganancia, con el disparador
en profundidad del mundo (Z_BORDE en metros) para que no dependa del tamano de
la ventana.

Con ese modelo, panedist.py da:

    vertical   llega a -26 px   8 episodios   pero dispara el 12.9% (6.2% es lo
              medido) y los episodios duran 27 frames (13 es lo medido)
    lateral    llega a -16 px   1 solo episodio de 159 frames (el original
              tuvo 6, de 3 a 16 frames)

O sea las MAGNITUDES ya estan bien, que era lo dificil. Falta la FRECUENCIA y
la FORMA de los episodios.

LO QUE SE BARRIA
================
    Z_BORDE      en que profundidad empieza a moverse la camara
    X_BORDE      a que distancia lateral del centro
    X_GANANCIA   cuanta camara por metro de exceso lateral

Y la ganancia vertical se deja fija en 13.8 px/m porque con Z_BORDE hasta 11.1
la frecuencia ya se ajusta bien: el tope de -26 sale del recorte, no de la
ganancia, asi que subirla solo deformaria la curva.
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
OBJ_FX, OBJ_FY = 0.029, 0.062
OBJ_DUR = 13.0


def medir(zb, xb, xg, n=1700, semillas=(7,)):
    fx, fy, dx_, dy_, xmin, ymin = [], [], [], [], [], []
    for semilla in semillas:
        p = Partido(n_humanos=0, dobles=False, court_key='hard',
                    semilla=semilla)
        cam = Camera(256, 224)
        cam.Z_BORDE = zb
        cam.X_BORDE = xb
        cam.X_GANANCIA = xg
        xs, ys = [], []
        for _ in range(n):
            p.update(1 / 60)
            cam.calc()
            cam.sigue_pelota(p.ball.ball.x, p.ball.ball.z)
            xs.append(cam.pan_x)
            ys.append(cam.pan_y)
        xs, ys = np.array(xs), np.array(ys)
        for a, acc in ((xs, (fx, dx_, xmin)), (ys, (fy, dy_, ymin))):
            mov = np.abs(a) >= UMBRAL
            cambios = np.diff(mov.astype(int))
            ini = list(np.nonzero(cambios == 1)[0] + 1)
            fin = list(np.nonzero(cambios == -1)[0] + 1)
            if mov[0]:
                ini.insert(0, 0)
            if mov[-1]:
                fin.append(len(mov) - 1)
            dur = [b - a2 + 1 for a2, b in zip(ini, fin)] or [OBJ_DUR]
            acc[0].append(float(mov.mean()))
            acc[1].append(float(np.median(dur)))
            acc[2].append(float(a.min()))
    return (float(np.mean(fy)), float(np.mean(fx)), float(np.mean(dy_)),
            float(np.mean(dx_)), float(np.mean(ymin)), float(np.mean(xmin)))


def main():
    print('=' * 78)
    print('AJUSTE FINAL DE LOS BORDES DE LA CAMARA')
    print('=' * 78)
    print()
    print(f'  objetivos: frec. vertical {OBJ_FY * 100:.1f}%, lateral '
          f'{OBJ_FX * 100:.1f}%, episodio {OBJ_DUR:.0f} frames')
    print()
    res = []
    for zb, xb, xg in product((9.8, 10.3, 10.7, 11.1),
                              (0.72, 0.78, 0.84, 0.90),
                              (0.85, 1.4, 2.0, 2.8)):
        fy, fx, dy_, dx_, ymin, xmin = medir(zb, xb, xg)
        e = (abs(fy - OBJ_FY) / OBJ_FY * 3.0
             + abs(fx - OBJ_FX) / OBJ_FX * 2.5
             + abs(dy_ - OBJ_DUR) / OBJ_DUR * 1.5
             + abs(dx_ - 8.0) / 8.0
             + abs(ymin + 26.0) / 26.0
             + abs(xmin + 16.0) / 16.0)
        res.append((e, zb, xb, xg, fx, dx_, xmin, fy, dy_, ymin))
    res.sort(key=lambda r: r[0])

    print(f'  {"puntaje":>9}{"z borde":>9}{"x borde":>9}{"x gan":>7}'
          f'{"frec x":>9}{"dur x":>7}{"tope x":>8}'
          f'{"frec y":>9}{"dur y":>7}{"tope y":>8}')
    print('  ' + '-' * 84)
    for e, zb, xb, xg, fx, dx_, xmin, fy, dy_, ymin in res[:12]:
        print(f'  {e:>9.3f}{zb:>9.2f}{xb:>9.2f}{xg:>7.2f}'
              f'{fx * 100:>8.1f}%{dx_:>7.0f}{xmin:>8.1f}'
              f'{fy * 100:>8.1f}%{dy_:>7.0f}{ymin:>8.1f}')
    print()
    e, zb, xb, xg, fx, dx_, xmin, fy, dy_, ymin = res[0]
    print('  LA MEJOR:')
    print(f'    Z_BORDE = {zb}      (fondo de pista en el clon: 11.885 m)')
    print(f'    X_BORDE = {xb}      X_GANANCIA = {xg}')
    print()
    print(f'    vertical  frec {fy * 100:.1f}% (6.2%)   tope {ymin:+.1f} (-26)  '
          f'episodio {dy_:.0f} frames (13)')
    print(f'    lateral   frec {fx * 100:.1f}% (2.9%)   tope {xmin:+.1f} (-16)  '
          f'episodio {dx_:.0f} frames (8)')
    print()
    print('  OJO con la lectura: los episodios del clon no tienen que coincidir')
    print('  con los del original, porque los rallies no son los mismos. Lo que')
    print('  tiene que coincidir es la FRECUENCIA y el TOPE, que son de la')
    print('  camara y no del juego que se esta disputando.')


if __name__ == '__main__':
    main()