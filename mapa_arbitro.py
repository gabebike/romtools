# -*- coding: utf-8 -*-
"""Mapa ASCII clasificado del entorno de la silla del arbitro (buf_7264).

USO:  python mapa_arbitro.py

Para fijar el recorte exacto del sprite: imprime x220..234, y64..124 con
una clase por pixel:
  . suelo marron (fondo)   : franja oscura del borde de pista   # verde pista
  O rosa/jugadora de arriba  @ contorno/negro   W blanco   Y amarillo
  s piel   r rojo   g gris   ? resto
"""
import numpy as np
from PIL import Image

FU = (r"R:\Documents\Mesen2\LuaScriptData\fl15_pantalla\png"
      r"\buf_7264.png")
SUELO = ((165, 115, 90), (173, 140, 115), (173, 107, 66), (165, 132, 107))
FRANJA = ((140, 66, 0), (90, 49, 0), (123, 66, 33), (173, 107, 66))

a = np.asarray(Image.open(FU).convert("RGB"))
X0, X1, Y0, Y1 = 218, 236, 64, 126

def clase(p):
    t = tuple(int(v) for v in p)
    if t in SUELO:
        return "."
    if t == (0, 0, 0):
        return "@"
    if t == (255, 255, 255):
        return "W"
    if t in ((181, 181, 0), (239, 239, 0), (132, 132, 0)):
        return "Y"
    if t in ((239, 173, 99), (206, 140, 66), (206, 140, 82), (181, 115, 41)):
        return "s"
    if t in ((148, 0, 41), (165, 0, 0)):
        return "r"
    if t in ((115, 115, 115), (165, 165, 165), (214, 214, 214)):
        return "g"
    if t in ((99, 82, 0), (90, 49, 0), (140, 66, 0)):
        return "f"   # cafes oscuros: contorno pelo O franja
    if t[1] > t[0] and t[1] > 100 and t[2] < 120:
        return "#"   # verde pista
    return "?"

print("    " + "".join(str(x // 10 % 10) for x in range(X0, X1)))
print("    " + "".join(str(x % 10) for x in range(X0, X1)))
for y in range(Y0, Y1):
    fila = "".join(clase(a[y, x]) for x in range(X0, X1))
    print("%3d %s" % (y, fila))
