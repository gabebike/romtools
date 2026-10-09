"""dump_bordes.py - VUELCA LOS DOS FIGURAS DE LOS BORDES, PIXEL A PIXEL.

Compara orig400.png con la captura de Godot en las dos cajas donde quedan
figuras de fondo (la gente pegada a los laterales de la pista) y las imprime
con una letra por color, para ver la forma exacta de cada una y que pone el
clon en su lugar.

Uso:  python dump_bordes.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
AQUI = Path(__file__).resolve().parent

CAJAS = (
    ('IZQ', 0, 8, 92, 122),
    ('DER', 249, 255, 64, 122),
)


def dump(o, g, nom, a, b, c, e):
    print('====', nom, 'x', a, '-', b, '  y', c, '-', e)
    cols: dict = {}

    def ci(col):
        t = tuple(int(v) for v in col)
        if t not in cols:
            cols[t] = chr(ord('a') + len(cols))
        return cols[t]

    rows = []
    for y in range(c, e + 1):
        so = ''
        sg = ''
        for x in range(a, b + 1):
            so += ci(o[y, x])
            sg += ci(g[y, x])
        rows.append((y, so, sg))
    print('  leyenda:')
    for t, k in cols.items():
        print('   ', k, t)
    for y, so, sg in rows:
        marca = 'IGUAL' if so == sg else 'DIF'
        print(f'   y={y:3d}  O {so}   C {sg}   {marca}')


def main() -> None:
    o = np.asarray(Image.open(AQUI / 'orig400.png').convert('RGB')).astype(int)
    g = np.asarray(Image.open(AQUI / 'salida' / 'captura_godot_256.png')
                   .convert('RGB')).astype(int)
    for nom, a, b, c, e in CAJAS:
        dump(o, g, nom, a, b, c, e)


if __name__ == '__main__':
    main()
