# -*- coding: utf-8 -*-
"""Mide el pan de un buf del demo correlacionando su BANDA de la red.

USO:  python mide_pan_buf_band.py [buf]

La textura del clon assets/fondos/banda_estadio.png (256x16, filas de mundo
103..118) se pinta en pantalla en x = pan_x - 1.  El damero del ROM
(0,156,41)/(90,132,115) da la fila 104+pan_y primero; luego se desliza la
textura por x para el mejor match (mediana de |diferencia|), pan_x = s + 1.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

FU = Path(r"R:\Documents\Mesen2\LuaScriptData\fl15_pantalla\png")
BANDA = Path(r"R:\Documents\Proyecto predeterminado\smash-tennis-godot"
             r"\assets\fondos\banda_estadio.png")
DAMERO = [(0, 156, 41), (90, 132, 115)]

buf = sys.argv[1] if len(sys.argv) > 1 else "buf_6128"
a = np.asarray(Image.open(FU / (buf + ".png")).convert("RGB")).astype(np.int16)
tex = np.asarray(Image.open(BANDA).convert("RGB")).astype(np.int16)

# 1) dy: filas con abundante verde damero (0,156,41).  El verde NO aparece
#    en la pista (solo el claro (90,132,115) si es su trama), asi que las
#    14 filas verdes son mundo 104..117 -> dy = primera - 104.
verde = np.all(a == DAMERO[0], axis=2)
cuenta = verde[:, 4:252].sum(axis=1)
filas = np.where(cuenta > 50)[0]
dy = int(filas.min()) - 104 if len(filas) else None
print("%s: damero verde en filas %s..%s -> dy %+d"
      % (buf, filas.min() if len(filas) else "-",
         filas.max() if len(filas) else "-",
         dy if dy is not None else -999))

# 2) dx: correlacion de las filas de damero contra la textura.
#    La textura en pantalla ocupa x = pan_x-1 .. pan_x+254; para cada
#    pan_x candidato se comparan las columnas validas de ambas.
y0 = 104 + dy
banda = a[y0:y0 + 14]
mejores = []
for p in range(-130, 82):
    x_lo, x_hi = max(0, p - 1), min(256, p + 255)
    xs = np.arange(x_lo, x_hi)
    if len(xs) < 80:
        continue
    d = np.median(np.abs(banda[:, xs] - tex[1:15, xs - p + 1]),
                  axis=0).sum()
    mejores.append((d, p))
mejores.sort()
for d, p in mejores[:4]:
    print("   pan_x=%+4d  dist=%.1f" % (p, d))
