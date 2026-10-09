"""diag_comp.py - ¿Qué es cada componente de jugadores_original.csv?

Mira los 2400 frames y clasifica cada bounding box por posición para saber
cuál es el jugador de cerca, el de lejos y las figuras de los bordes.
"""
from __future__ import annotations

import numpy as np

SALIDA = 'salida/jugadores_original.csv'

b = np.loadtxt(SALIDA, delimiter=',', skiprows=1)
print('frames', b.shape[0])

for k in range(4):
    c = 1 + k * 5
    m = np.isfinite(b[:, c])
    x0, y0, x1, y1, n = (b[m, c + i] for i in range(5))
    print(f'\ncomp{k}: n={int(m.sum())}')
    print(f'  x0  min {x0.min():5.0f} p10 {np.percentile(x0,10):5.0f} '
          f'med {np.median(x0):5.0f} p90 {np.percentile(x0,90):5.0f} max {x0.max():5.0f}')
    print(f'  x1  min {x1.min():5.0f} p10 {np.percentile(x1,10):5.0f} '
          f'med {np.median(x1):5.0f} p90 {np.percentile(x1,90):5.0f} max {x1.max():5.0f}')
    print(f'  y0  min {y0.min():5.0f} p10 {np.percentile(y0,10):5.0f} '
          f'med {np.median(y0):5.0f} p90 {np.percentile(y0,90):5.0f} max {y0.max():5.0f}')
    print(f'  y1  min {y1.min():5.0f} p10 {np.percentile(y1,10):5.0f} '
          f'med {np.median(y1):5.0f} p90 {np.percentile(y1,90):5.0f} max {y1.max():5.0f}')
    print(f'  px  med {np.median(n):5.0f} max {n.max():5.0f}   ancho med '
          f'{np.median(x1-x0):4.0f}  alto med {np.median(y1-y0):4.0f}')

# ¿cuántas veces hay solape entre comp0/comp1 en Y?
c0, c1 = 1, 6
m = np.isfinite(b[:, c0]) & np.isfinite(b[:, c1])
y10, y11 = b[m, c0 + 3], b[m, c1 + 3]
print(f'\ncomp0.y1 p10 {np.percentile(y10,10):.0f} med {np.median(y10):.0f} '
      f'p90 {np.percentile(y10,90):.0f}   comp1.y1 p90 {np.percentile(y11,90):.0f}')

# frames sueltos
print('\n12 frames al azar:')
for f in np.linspace(0, 2399, 12).astype(int):
    r = b[f]
    s = f'  f{int(r[0]):4d}'
    for k in range(4):
        c = 1 + k * 5
        if np.isfinite(r[c]):
            s += (f'  c{k}:x{int(r[c])}..{int(r[c+2])} y{int(r[c+1])}..'
                  f'{int(r[c+3])} n{int(r[c+4])}')
        else:
            s += f'  c{k}:-'
    print(s)
