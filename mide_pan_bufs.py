# -*- coding: utf-8 -*-
"""Mide el pan (dx, dy) de cada buf_*.png de fl15_pantalla.

USO:  python mide_pan_bufs.py

La banda de la red del ROM ocupa la fila del mundo 103 con su linea blanca
superior cruzando el mundo x -1..254.  Por frame:
  * fila con mas blancos en y85..175  -> dy = fila - 103
  * extremos de la linea blanca       -> dx = xmax - 254  (o xmin + 1)
Se imprimen los dos estimadores de dx para ver si concuerdan (si la linea
esta recortada a un lado, solo vale el otro).
"""
from pathlib import Path

import numpy as np
from PIL import Image

FU = Path(r"K:\Documents\Mesen2\LuaScriptData\fl15_pantalla\png")

print("frame  fila  dy    xmin xmax   dx_izq dx_der")
for p in sorted(FU.glob("buf_*.png"), key=lambda q: int(q.stem.split("_")[1])):
    a = np.asarray(Image.open(p).convert("RGB")).astype(int)
    blanco = np.all(a == 255, axis=2)
    cuenta = blanco[85:175, :].sum(axis=1)
    fila = 85 + int(cuenta.argmax())
    xs = np.where(blanco[fila])[0]
    # la linea puede venir interrumpida: quedarse con el tramo principal
    xmin, xmax = int(xs.min()), int(xs.max())
    print("%6s  %3d  %+3d  %4d %4d   %s  %s"
          % (p.stem[4:], fila, fila - 103, xmin, xmax,
             "%+4d" % (xmin + 1) if xmin > 0 else " -- ",
             "%+4d" % (xmax - 254) if xmax < 255 else " -- "))
