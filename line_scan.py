# -*- coding: utf-8 -*-
"""Sondea en un frame de referencia las lineas VERTICALES de la pista.

USO:  python line_scan.py ruta.png [y0=52] [y1=96]

Para cada columna cuenta px de colores de linea (candidatos) en la banda
indicada, excluyendo la banda de la linea de servicio horizontal, e
imprime las columnas con mas px.  Sirve para elegir la columna de la
LINEA CENTRAL como referencia de pan_x.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

LINEAS = [(148, 148, 165), (140, 148, 255), (165, 165, 165),
          (181, 181, 198), (231, 231, 231)]


def main():
    ruta = Path(sys.argv[1])
    y0 = int(sys.argv[2]) if len(sys.argv) > 2 else 52
    y1 = int(sys.argv[3]) if len(sys.argv) > 3 else 96
    a = np.asarray(Image.open(ruta).convert("RGB"))
    print("tamanio:", a.shape)
    mascara = np.zeros(a.shape[:2], bool)
    for c in LINEAS:
        mascara |= ((a[:, :, 0] == c[0]) & (a[:, :, 1] == c[1])
                    & (a[:, :, 2] == c[2]))
    banda = mascara[y0:y1].copy()
    # excluye la banda de la linea de servicio horizontal (y ~ 76..82)
    banda[76 - y0:83 - y0] = False
    cuenta = banda.sum(axis=0)
    top = np.argsort(-cuenta)[:12]
    print("columnas con mas px de linea en y=%d..%d (sin 76..82):" % (y0, y1))
    for x in sorted(top):
        print("   x=%3d  %d px" % (int(x), int(cuenta[x])))
    # filas largas horizontales (linea de fondo) en todo el frame
    filas = mascara.sum(axis=1)
    largas = [(int(y), int(filas[y])) for y in range(a.shape[0])
              if filas[y] >= 80]
    print("filas con >=80 px de linea:", largas)
    # colores de linea por fila candidata
    if largas:
        y = largas[0][0]
        vals, cnts = np.unique(a[y][mascara[y]], axis=0, return_counts=True)
        print("fila %d, colores de linea:" % y,
              [(tuple(int(v) for v in vals[i]), int(cnts[i]))
               for i in range(len(vals))])


if __name__ == "__main__":
    main()
