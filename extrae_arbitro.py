# -*- coding: utf-8 -*-
"""Extrae el ARBITRO EN SILLA del demo (buf_7264) con alpha por color de fondo.

USO:  python extrae_arbitro.py

El fondo en la zona (suelo marron moteado + valla teal + pista verde) se
clasaifica por su paleta conocida; TODO lo demas (silla blanca, contornos,
piel, ropa) es figura.  Guarda el recorte con transparencia y ancha la
ancla de mundo estimada (dx del frame + x pantalla).
"""
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

FU = Path(r"K:\Documents\Mesen2\LuaScriptData\fl15_pantalla\png"
          r"\buf_7264.png")
# el recorte crudo queda en salida/ para compararlo; el asset final es el
# marco de juez_<backdrop> (15x74 anclado en mundo (251,47), como la noche:
# la primera fila opaca del marco es la 21 = mundo 68, donde empieza la silla)
CROP = Path(r"K:\Documents\Proyecto predeterminado\romtools\salida"
            r"\arbitro_demo_crop.png")
SAL = Path(r"K:\Documents\Proyecto predeterminado\smash-tennis-godot"
           r"\assets\sprites\juez_estadio.png")
MUNDO_X, MUNDO_Y = 251, 47     # ancla del marco (igual que juez_noche)
ANCLA_X, ANCLA_Y = 251, 68     # ancla de MI contenido (mundo)
# ventana medida con mapa_arbitro.py: X0=228 deja FUERA la franja oscura del
# borde de pista (x222..223) y el verde de la pista; el mueble empieza en
# x228 (pies y pata izquierda tocan x228 sin cortarse).  Quedan restos de la
# pierna de la jugadora rosa en el rectangulo LIMPIA.
X0, Y0, X1, Y1 = 228, 66, 251, 134
LIMPIA = (0, 10, 0, 3)   # crop-local: x0..3 y0..10 = pierna/zapato de la rosa
# colores de FONDO del suelo del demo (tramado), medidos en el histograma
FONDO = ((165, 115, 90), (173, 140, 115), (173, 107, 66), (165, 132, 107))

im = Image.open(FU).convert("RGB")
a = np.asarray(im)[Y0:Y1, X0:X1]
c = Counter(map(tuple, a.reshape(-1, 3).tolist()))
print("colores del recorte (top 20):")
for col, n in c.most_common(20):
    print("   %s x%d" % (str(col), n))

# fondo = solo lo CONECTADO al borde (flood-fill 4-dir sobre el set FONDO)
h, w = a.shape[:2]
es_fondo = np.all(a == FONDO[0], axis=2)
for col in FONDO[1:]:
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
# recortar los restos de la jugadora rosa (pierna/zapato y66..76, x228..231)
ya, yb, xa, xb = LIMPIA
figura[ya:yb + 1, xa:xb + 1] = False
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
print("pan derivado: dx %+d  dy %+d (esperado -23 / 0)"
      % (X0 + x0 - ANCLA_X, Y0 + y0 - ANCLA_Y))

# marco final: 15x74 en mundo (251,47); contenido en (251,68) -> fila 21
marco = np.zeros((74, 15, 4), np.uint8)
ox, oy = ANCLA_X - MUNDO_X, ANCLA_Y - MUNDO_Y
assert 0 <= ox and ox + x1 - x0 <= 15 and 0 <= oy and oy + y1 - y0 <= 74, \
    "el contenido no cabe en el marco"
marco[oy:oy + y1 - y0, ox:ox + x1 - x0] = rec
Image.fromarray(marco).save(SAL)
print("escrito:", SAL, (15, 74), "contenido en", (ox, oy))
