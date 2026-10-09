"""zoom_ascii.py - VUELCA UNA CAJA DE orig400.png Y DE LA CAPTURA EN ASCII.

Para ver la FORMA de lo que falta sin depender de visores de imagen: una letra
por color, el original arriba y el clon debajo, y la diferencia marcada.

Uso:  python zoom_ascii.py x0 x1 y0 y1
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
AQUI = Path(__file__).resolve().parent


def main() -> None:
    a, b, c, e = (int(v) for v in sys.argv[1:5])
    o = np.asarray(Image.open(AQUI / 'orig400.png').convert('RGB')).astype(int)
    g = np.asarray(Image.open(AQUI / 'salida' / 'captura_godot_256.png')
                   .convert('RGB')).astype(int)
    cols: dict = {}

    def ci(col):
        t = tuple(int(v) for v in col)
        if t not in cols:
            cols[t] = chr(ord('a') + len(cols))
        return cols[t]

    print(f'caja x{a}-{b} y{c}-{e}   (O = original, C = clon, X = difiere)')
    print('  leyenda:')
    for t, k in cols.items():
        print('   ', k, t)
    print('    x   ' + ''.join(str((a + i) // 10 % 10)
                              for i in range(b - a + 1)))
    print('        ' + ''.join(str((a + i) % 10)
                              for i in range(b - a + 1)))
    for y in range(c, e + 1):
        so = ''
        sg = ''
        for x in range(a, b + 1):
            so += ci(o[y, x])
            sg += ci(g[y, x])
        dif = ''.join('X' if p != q else '.' for p, q in zip(so, sg))
        print(f'  O{y:3d}  {so}')
        print(f'  C{y:3d}  {sg}')
        print(f'  d{y:3d}  {dif}')
    # la leyenda al final tambien, que es cuando se necesita
    print('  leyenda:')
    for t, k in cols.items():
        print('   ', k, t)


if __name__ == '__main__':
    main()
