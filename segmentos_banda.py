# -*- coding: utf-8 -*-
"""Segmentos de color por fila: (a) la banda de buf_6128 y de la textura
para localizar el POST y el CABLE, (b) las lineas verticales de buf_7264
para fijar su pan_x por proyeccion.

USO:  python segmentos_banda.py
"""
from pathlib import Path

import numpy as np
from PIL import Image

FU = Path(r"K:\Documents\Mesen2\LuaScriptData\fl15_pantalla\png")
TEX = Path(r"K:\Documents\Proyecto predeterminado\smash-tennis-godot"
           r"\assets\fondos\banda_estadio.png")


def segs(a, y, x0, x1):
    """runs de color (valor RGB) en la fila y de x0 a x1."""
    out = []
    ini = x0
    for x in range(x0 + 1, x1 + 1):
        if x == x1 or tuple(a[y, x]) != tuple(a[y, x - 1]):
            if x - ini >= 2:
                out.append((ini, x - 1, tuple(int(v) for v in a[y, ini])))
            ini = x
    return out


rom = np.asarray(Image.open(FU / "buf_6128.png").convert("RGB"))
tex = np.asarray(Image.open(TEX).convert("RGB"))

print("== buf_6128 (dy+2) ==")
for y in (104, 105, 110, 115, 119, 120):
    print(" fila %3d: %s" % (y, segs(rom, y, 0, 70)))

print("== banda_estadio.png (mundo 103..118) ==")
for y in (0, 1, 2, 7, 12, 15):
    print(" fila %3d: %s" % (y, segs(tex, y, 0, 70)))


def blancos(a, x0, x1):
    m = np.all(a >= 248, axis=2)
    out = {}
    for y in range(40, 210):
        idx = np.where(m[y, x0:x1])[0]
        runs = []
        if len(idx):
            ini = prev = idx[0]
            for i in idx[1:]:
                if i == prev + 1:
                    prev = i
                else:
                    runs.append((int(ini + x0), int(prev + x0)))
                    ini = prev = i
            runs.append((int(ini + x0), int(prev + x0)))
        out[y] = runs
    return out


b = np.asarray(Image.open(FU / "buf_7264.png").convert("RGB"))
print("== buf_7264: runs blancos DERECHOS (x140..256) ==")
rb = blancos(b, 140, 256)
# proyeccion del lateral derecho (simetrica a la izquierda: 253 - x_izq
# con centro 126,5): x_der(row) ~ 253 - (30 - 0,103*(row-48)) para dobles
# (pan0).  Imprimimos las runs por fila para ajustar a mano.
for y in (55, 70, 85, 100, 130, 150, 170, 190, 200):
    print(" fila %3d: %s" % (y, rb[y][:4]))
