# -*- coding: utf-8 -*-
"""Bordes laterales de todos los buf_*.png de fl15_pantalla, ampliados.

USO:  python bordes_fl15.py [salida.png]

Recorta x0..40 (izquierda) y x216..256 (derecha) de cada frame y los
monta en dos columnas ampliadas x4 con la etiqueta, para inventariar
las figuras de fuera de pista (arbitro, jueces, publico) sin abrir 18
PNGs de uno en uno.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

FU = Path(r"K:\Documents\Mesen2\LuaScriptData\fl15_pantalla\png")
SAL = Path(sys.argv[1]) if len(sys.argv) > 1 else \
    Path(r"C:\Users\gab3\AppData\Local\Temp\opencode\bordes_fl15.png")
ESC = 4
X_IZQ, X_DER = (0, 40), (216, 256)

arch = sorted(FU.glob("buf_*.png"), key=lambda p: int(p.stem.split("_")[1]))
celdas = []
for p in arch:
    im = Image.open(p).convert("RGB")
    for nom, (x0, x1) in (("IZQ", X_IZQ), ("DER", X_DER)):
        c = im.crop((x0, 0, x1, 224)).resize(
            ((x1 - x0) * ESC, 224 * ESC), Image.NEAREST)
        celdas.append(("%s %s" % (p.stem[4:], nom), c))

COLS = 6
CW = (X_IZQ[1] - X_IZQ[0]) * ESC
filas = (len(celdas) + COLS - 1) // COLS
m = Image.new("RGB", (COLS * (CW + 4), filas * (224 * ESC + 12)),
              (16, 16, 20))
d = ImageDraw.Draw(m)
for i, (etq, im) in enumerate(celdas):
    x, y = (i % COLS) * (CW + 4), (i // COLS) * (224 * ESC + 12)
    m.paste(im, (x, y + 12))
    d.text((x + 2, y + 2), etq, fill=(255, 255, 255))
m.save(SAL)
print("escrito:", SAL, m.size)
