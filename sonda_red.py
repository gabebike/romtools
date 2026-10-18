# -*- coding: utf-8 -*-
"""Sonda: suma por fila de colores de linea en bandas de la red.

USO:  python sonda_red.py ruta.png [y0=60] [y1=130]

Imprime, fila a fila, cuantos px de la mascara de colores de linea hay
(3 colores de mira_grab.py) y cuantos con la mascara amplia (incluye
(181,181,198) y blanco), para decidir el umbral del bloque de la red.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ESTRECHA = [(148, 148, 165), (140, 148, 255), (165, 165, 165)]
AMPLIA = ESTRECHA + [(181, 181, 198), (231, 231, 231)]


def mascara(a, cols):
    m = np.zeros(a.shape[:2], bool)
    for c in cols:
        m |= ((a[:, :, 0] == c[0]) & (a[:, :, 1] == c[1])
              & (a[:, :, 2] == c[2]))
    return m


def main():
    ruta = Path(sys.argv[1])
    y0 = int(sys.argv[2]) if len(sys.argv) > 2 else 60
    y1 = int(sys.argv[3]) if len(sys.argv) > 3 else 130
    a = np.asarray(Image.open(ruta).convert("RGB"))
    if a.shape[0] != 224 or a.shape[1] != 256:
        a = np.asarray(Image.open(ruta).convert("RGB")
                       .resize((256, 224), Image.NEAREST))
    me = mascara(a, ESTRECHA)
    ma = mascara(a, AMPLIA)
    print(ruta.name, a.shape)
    print(" fila  estrecha  amplia")
    for y in range(y0, y1):
        se = int(me[y, 4:252].sum())
        sa = int(ma[y, 4:252].sum())
        marca = " <== >=80" if se >= 80 else ""
        if sa >= 40:
            print("  %3d   %5d   %5d%s" % (y, se, sa, marca))


if __name__ == "__main__":
    main()
