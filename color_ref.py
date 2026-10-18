# -*- coding: utf-8 -*-
"""Muestrea los colores de las LINEAS de la pista en un frame de referencia.

USO:  python color_ref.py ruta.png [fila_base=47] [col_centro=128]

Imprime las corridas de color a lo largo de la fila de la linea de fondo
(far baseline) y de la columna central, para identificar el color exacto
de las lineas y poder medir el pan de camara en cualquier frame.
"""
import sys
from itertools import groupby

import numpy as np
from PIL import Image


def corridas(seq):
    out = []
    lista = [tuple(int(v) for v in px) for px in seq]
    for k, g in groupby(lista):
        out.append((k, len(list(g))))
    return out


def main():
    ruta = sys.argv[1]
    fila = int(sys.argv[2]) if len(sys.argv) > 2 else 47
    col = int(sys.argv[3]) if len(sys.argv) > 3 else 128
    im = Image.open(ruta).convert("RGB")
    a = np.asarray(im)
    print("tamanio:", im.size)
    rc = corridas(a[fila])
    print("fila %d, corridas >=3 px:" % fila)
    for c, n in rc:
        if n >= 3:
            print("   ", c, n)
    rc2 = corridas(a[:, col])
    print("col %d, corridas >=3 px:" % col)
    for c, n in rc2:
        if n >= 3:
            print("   ", c, n)
    # color de linea mas frecuente en la caja del centro (100..156, 40..110)
    caja = a[40:110, 100:157].reshape(-1, 3)
    vals, cnts = np.unique(caja, axis=0, return_counts=True)
    ord_ = np.argsort(-cnts)[:8]
    print("colores frecuentes en caja central:")
    for i in ord_:
        print("   ", tuple(int(v) for v in vals[i]), int(cnts[i]))


if __name__ == "__main__":
    main()
