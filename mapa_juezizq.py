# -*- coding: utf-8 -*-
"""Mapa ASCII clasificado del JUEZ IZQUIERDO del demo (buf_6128).

USO:  python mapa_juezizq.py

Fija el recorte del sprite: x8..34, y92..128, una clase por pixel:
  . suelo marron   W blanco   @ negro   s piel   j chaqueta verde
  r rojo/castaño   g gris     ? resto (mirar color)
"""
import numpy as np
from PIL import Image

FU = (r"K:\Documents\Mesen2\LuaScriptData\fl15_pantalla\png"
      r"\buf_6128.png")
SUELO = ((165, 115, 90), (173, 140, 115), (173, 107, 66), (165, 132, 107))

a = np.asarray(Image.open(FU).convert("RGB"))
X0, X1, Y0, Y1 = 8, 34, 92, 128
vistos = {}


def clase(p):
    t = tuple(int(v) for v in p)
    if t in SUELO:
        return "."
    if t == (0, 0, 0):
        return "@"
    if t in ((255, 255, 255), (214, 214, 214)):
        return "W"
    if t in ((115, 115, 115), (165, 165, 165), (148, 148, 165)):
        return "g"
    if t in ((239, 173, 99), (206, 140, 66), (206, 140, 82), (181, 115, 41)):
        return "s"
    if t[1] > t[0] and t[1] > 40 and t[2] < t[1]:
        return "j"   # verdes: chaqueta / pista
    if t in ((181, 115, 41), (140, 66, 0), (123, 66, 33), (90, 49, 0),
             (165, 82, 41)):
        return "r"
    vistos.setdefault(t, 0)
    vistos[t] += 1
    return "?"


print("    " + "".join(str(x // 10 % 10) for x in range(X0, X1)))
print("    " + "".join(str(x % 10) for x in range(X0, X1)))
for y in range(Y0, Y1):
    fila = "".join(clase(a[y, x]) for x in range(X0, X1))
    print("%3d %s" % (y, fila))
print("\ncolores '?' no clasificados:")
for t, n in sorted(vistos.items(), key=lambda kv: -kv[1]):
    print("   %s x%d" % (str(t), n))
