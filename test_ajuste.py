"""
test_ajuste.py - comprobar que ajustar_vertical() recupera lo que se le dio.

Antes de fiarse de las velocidades medidas hay que comprobar que el ajuste
encuentra una trayectoria CONOCIDA. Se sintetiza una, se le pasa el mismo
ajuste y se mira cuanto error sale. Si el ajuste no recupera una trayectoria
perfecta, las cifras que dé de la pelota real no valen nada.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from pelota9 import ajustar_vertical, y_suelo, k_altura, G_FRAME

sys.stdout.reconfigure(encoding='utf-8', errors='replace')


def sintetiza(z0, vz, h0, vy, n=11):
    t = np.arange(n, dtype=float)
    z = z0 + vz * t
    h = h0 + vy * t - 0.5 * G_FRAME * t * t
    return y_suelo(z) - k_altura(z) * h


def main():
    print(f'{"z0":>7}{"vz":>8}{"h0":>7}{"vy":>8}   ->'
          f'{"z0":>8}{"vz":>8}{"h0":>8}{"vy":>8}{"rms px":>9}  estado')
    print('-' * 78)
    casos = [
        # z0, vz (m/frame), h0 (m), vy (m/frame)
        (0.0, 0.60, 1.20, 0.02),
        (0.0, 0.60, 0.00, -0.10),
        (-8.0, 0.55, 1.50, 0.00),
        (8.0, -0.55, 1.50, 0.00),
        (0.0, 0.00, 0.30, 0.00),
        (5.0, 0.40, 0.80, 0.01),
    ]
    fallos = 0
    for z0, vz, h0, vy in casos:
        py = sintetiza(z0, vz, h0, vy)
        ts = np.arange(len(py), dtype=float)
        r = ajustar_vertical(ts, py)
        if r is None:
            print(f'{z0:>7.2f}{vz:>8.3f}{h0:>7.2f}{vy:>8.3f}   ->'
                  f'{"None":>8}{"":>8}{"":>8}{"":>8}{"":>9}  RECHAZADO')
            fallos += 1
            continue
        (f0, f1, f2, f3), rms = r
        err = max(abs(f0 - z0), abs(f1 - vz), abs(f2 - h0), abs(f3 - vy))
        marca = 'ok' if err < 0.02 else 'ERROR'
        if err >= 0.02:
            fallos += 1
        print(f'{z0:>7.2f}{vz:>8.3f}{h0:>7.2f}{vy:>8.3f}   ->'
              f'{f0:>8.2f}{f1:>8.3f}{f2:>7.2f}{f3:>8.3f}{rms:>8.3f}  {marca}')

    print()
    print(f'  {fallos} de {len(casos)} fallan')
    print()
    print('  Si fallan, el problema es del ajuste y hay que arreglarlo ANTES')
    print('  de mirar ninguna velocidad de la pelota real.')


if __name__ == '__main__':
    main()
