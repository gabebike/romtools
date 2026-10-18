# -*- coding: utf-8 -*-
"""Extrae el JUEZ IZQUIERDO del demo (buf_6128) con alpha por color de fondo.

USO:  python extrae_juezizq.py

Oficial con chaqueta verde sentado en el taburete blanco a la izquierda de la
pista (buf_6128, pan medido dx +17..+20 dy +2).  El fondo (suelo marron) se
clasaifica por paleta; el poste de la red (x25..26) y la banda (x>=27) quedan
fuera de la ventana.  Guarda el recorte ajustado al bbox y ancha la ancla.
"""
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

FU = Path(r"K:\Documents\Mesen2\LuaScriptData\fl15_pantalla\png"
          r"\buf_6128.png")
# el recorte crudo queda en salida/ para compararlo; el asset final es el
# marco de juez_izq_<backdrop> (90x207 anclado en mundo (-73,0), como la
# noche): el oficial ocupa el mundo (-7..5, 94..121) -> casillas (66,94)
CROP = Path(r"K:\Documents\Proyecto predeterminado\romtools\salida"
            r"\juez_izq_demo_crop.png")
SAL = Path(r"K:\Documents\Proyecto predeterminado\smash-tennis-godot"
           r"\assets\sprites\juez_izq_estadio.png")
MUNDO_X, MUNDO_Y = -73, 0      # ancla del marco (igual que juez_izq_noche)
ANCLA_X, ANCLA_Y = -7, 94      # ancla de MI contenido (mundo, dx+20 dy+2)
# ventana del mapa_juezizq.py: X1=25 corta ANTES del poste (x25..26)
X0, Y0, X1, Y1 = 12, 95, 25, 124
FONDO = ((165, 115, 90), (173, 140, 115), (173, 107, 66), (165, 132, 107))

im = Image.open(FU).convert("RGB")
a = np.asarray(im)[Y0:Y1, X0:X1]
c = Counter(map(tuple, a.reshape(-1, 3).tolist()))
print("colores del recorte (top 20):")
for col, n in c.most_common(20):
    print("   %s x%d" % (str(col), n))

# fondo = solo lo CONECTADO al borde (flood-fill 4-dir sobre el set FONDO)
h, w = a.shape[:2]
es_fondo = np.zeros((h, w), bool)
for col in FONDO:
    es_fondo |= np.all(a == col, axis=2)
visitado = np.zeros((h, w), bool)
cola = []
for x in range(w):
    for y in (0, h - 1):
        if es_fondo[y, x]:
            cola.append((y, x))
for y in range(h):
    for x in (0, w - 1):
        if es_fondo[y, x]:
            cola.append((y, x))
while cola:
    y, x = cola.pop()
    if visitado[y, x]:
        continue
    visitado[y, x] = True
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        ny, nx = y + dy, x + dx
        if 0 <= ny < h and 0 <= nx < w and not visitado[ny, nx] \
                and es_fondo[ny, nx]:
            cola.append((ny, nx))

figura = ~visitado
ys, xs = np.where(figura)
x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
print("figura: bbox x %d..%d  y %d..%d  (%dx%d), %d px"
      % (x0, x1, y0, y1, x1 - x0, y1 - y0, figura.sum()))

rec = np.dstack([a, np.where(figura, 255, 0).astype(np.uint8)])[y0:y1, x0:x1]
CROP.parent.mkdir(parents=True, exist_ok=True)
Image.fromarray(rec).save(CROP)
print("recorte:", CROP, (x1 - x0, y1 - y0))
print("ancla pantalla (sin panear): x %d  y %d  (x %d..%d, y %d..%d)"
      % (X0 + x0, Y0 + y0, X0 + x0, X0 + x1, Y0 + y0, Y0 + y1))
print("pan derivado: dx %+d  dy %+d (esperado +20 / +2)"
      % (X0 + x0 - ANCLA_X, Y0 + y0 - ANCLA_Y))

# marco final: 90x207 en mundo (-73,0); contenido en (-7,94) -> casilla (66,94)
marco = np.zeros((207, 90, 4), np.uint8)
ox, oy = ANCLA_X - MUNDO_X, ANCLA_Y - MUNDO_Y
assert 0 <= ox and ox + x1 - x0 <= 90 and 0 <= oy and oy + y1 - y0 <= 207, \
    "el contenido no cabe en el marco"
marco[oy:oy + y1 - y0, ox:ox + x1 - x0] = rec
Image.fromarray(marco).save(SAL)
print("escrito:", SAL, (90, 207), "contenido en", (ox, oy))
