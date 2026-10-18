# -*- coding: utf-8 -*-
"""Collage de los buf_*.png de fl15_pantalla con etiqueta de frame.

USO:  python collage_fl15.py [salida.png]

Para inventariar las figuras laterales (arbitro, jueces) sin abrir 18
PNG de uno en uno.  Grid de 6 columnas, etiqueta de frame sobre cada
miniatura (fuente 8 px, texto blanco con sombra).
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

FU = Path(r"K:\Documents\Mesen2\LuaScriptData\fl15_pantalla\png")
SAL = Path(sys.argv[1]) if len(sys.argv) > 1 else \
    Path(r"C:\Users\gab3\AppData\Local\Temp\opencode\collage_fl15.png")

arch = sorted(FU.glob("buf_*.png"), key=lambda p: int(p.stem.split("_")[1]))
COLS = 6
W, H = 256, 224
filas = (len(arch) + COLS - 1) // COLS
m = Image.new("RGB", (COLS * W, filas * (H + 10)), (16, 16, 20))
d = ImageDraw.Draw(m)
for i, p in enumerate(arch):
    im = Image.open(p).convert("RGB")
    x, y = (i % COLS) * W, (i // COLS) * (H + 10)
    m.paste(im, (x, y + 10))
    d.text((x + 2, y + 1), p.stem, fill=(255, 255, 255))
m.save(SAL)
print("escrito:", SAL, m.size, len(arch), "frames")
