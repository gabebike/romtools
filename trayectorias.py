"""
trayectorias.py - LOS MISMOS GOLPES, CORRIENDO EN PYTHON.

PAR QUE HACE FALTA ESTE
=======================
Para comparar la fisica del GDScript con la del Python hay que tirar los MISMOS
24 golpes con la MISMA condicion inicial y sacar las MISMAS coordenadas. El
GDScript lo hace en tools/verificar.gd; este escribe la mitad del Python.

Los golpes son los 24 de la tabla del ROM, con su velocidad y su vz, porque son
los que estan calibrados. Si uno concreto difiere, ya se sabe cual es sin
tener que buscar.

LA CONDICION INICIAL
====================
Sale desde detras de la linea de fondo, que es donde saca el servidor, con la
altura de la pelota y la vz del golpe. La velocidad horizontal va hacia +z, que
es hacia el jugador de cerca. Y el paso es el fijo de 60 Hz, con la subdivision
adaptativa que hace la propia simulacion.

EL RESULTADO ES UN .txt QUE SE COMPARA
======================================
    ver_referencia.py  escribe este fichero
    godot --headless tools/verificar.gd  lo lee y compara

Si las dos mitades dicen lo mismo, la traslacion es fiel. Si no, el archivo
imprime el golpe y el punto donde se separan.
"""
from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent / 'smash-tennis-py'
DESTINO = Path(__file__).resolve().parent.parent / 'smash-tennis-godot' / 'trayectorias.txt'
sys.path.insert(0, str(RAIZ))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from math import atan2, cos, sin              # noqa: E402

from src.sim.ball import BallSim            # noqa: E402
from src.sim.court import (                  # noqa: E402
    BASELINE_HALF, DOUBLES_HALF_W, SURFACES,
)
from src.sim.shots import SHOTS               # noqa: E402

PASOS = 240
DT = 1.0 / 60.0


def main():
    filas = []
    for sh in SHOTS:
        sim = BallSim(SURFACES['hard'], fixed_dt=DT)
        hw = DOUBLES_HALF_W * 0.32
        # El lanzamiento es el de match.py al final de golpear(), con sp sin
        # ajustes para que el caso sea reproducible:
        #
        #     la = atan2(sh.vz, max(4.0, sp))
        #     vx = sp * cos(la)      vz = sp * cos(la)
        #     vy = sp * sin(la)
        #
        # OJO: la velocidad HORIZONTAL no es sp, es sp*cos(la). Al principio
        # pasé sp como vz y la pelota salía disparada: 567 rebotes y acababa a
        # 44 m de la red. Eso no es un error de la física, es un launches mal
        # escrito, y por eso hay que comparar contra el Python y no contra una
        # intuición.
        sp = sh.speed
        la = atan2(sh.vz, max(4.0, sp))
        vh = sp * cos(la)
        vy = sp * sin(la)
        # sale desde detras de la linea de fondo, que es donde saca el servidor,
        # y va hacia +z, que es hacia el jugador de cerca
        sim.launch(hw * 0.32, 1.0, -BASELINE_HALF - 0.35,
                   vh, vy, vh, sh.spin)
        for _ in range(PASOS):
            sim.step(DT)
            if not sim.ball.alive:
                break
        b = sim.ball
        filas.append((sh.idx, 'final', f'{b.x:.9f}', f'{b.y:.9f}',
                      f'{b.z:.9f}', sh.family, sh.variant,
                      str(b.bounces), str(b.crossed_net).lower()))

    cab = [
        '# TRAYECTORIAS DE REFERENCIA, EN PYTHON.',
        '# GENERADO POR romtools/trayectorias.py. Lo lee tools/verificar.gd',
        '# para comparar con el GDScript.',
        '#',
        '# La misma condicion inicial y los mismos pasos en los dos proyectos.',
        f'# Pasos: {PASOS} a {DT:.6f} s. Saque desde detras de la linea de fondo.',
        '#',
        '# golpe\tdonde\tx\ty\tz\tfamilia\tvariante\trebotes\tcruzo_red',
    ]
    for f in filas:
        cab.append('\t'.join(str(v) for v in f))
    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    DESTINO.write_text('\n'.join(cab) + '\n', encoding='utf-8')
    print(f'trayectorias.txt  {DESTINO.stat().st_size} bytes  '
          f'{len(filas)} golpes')
    print()
    print('  los 24 golpes, desde detras de la linea de fondo:')
    print(f'  {"idx":>4}{"familia":>12}{"var":>6}{"x":>10}{"y":>10}'
          f'{"z":>10}{"reb":>5}')
    for f in filas[:8]:
        print(f'  {f[0]:>4}{f[5]:>12}{f[6]:>6}{float(f[2]):>10.3f}'
              f'{float(f[3]):>10.3f}{float(f[4]):>10.3f}{f[7]:>5}')
    print('  ...')
    print()
    print('  Ahora: godot --headless --path smash-tennis-godot '
          'tools/verificar.gd')


if __name__ == '__main__':
    main()