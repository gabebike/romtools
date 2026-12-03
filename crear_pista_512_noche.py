#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""crear_pista_512_noche.py - Compone el lienzo 512x512 completo de la pista 'noche'.
Reune:
  - orig400.png (mundo 0..255, 0..223 -> mapa 128..383, 128..351)
  - banda_alta_noche.png (mundo -42..-1, mapa x 0..511, y 86..127)
  - cuna_alta_noche.png (mundo x256..382, y0..145 -> mapa x384..510, y128..273)
  - cuna_noche.png (mundo x288..382, y48..302 -> mapa x416..510, y176..430)
  - muro_noche.png (mundo x0..255, y206..382 -> mapa x128..383, y334..510)
  - juez_izq_noche.png (mundo x-73..16, y0..206 -> mapa x55..144, y128..334)
  - juez_noche.png (mundo x251..265, y47..120 -> mapa x379..393, y175..248)
"""
import numpy as np
from PIL import Image
from pathlib import Path

FONDOS = Path(r"R:\Documents\Proyecto predeterminado\smash-tennis-godot\assets\fondos")
SPRITES = Path(r"R:\Documents\Proyecto predeterminado\smash-tennis-godot\assets\sprites")
ROMTOOLS = Path(r"R:\Documents\Proyecto predeterminado\romtools")

# Crear lienzo 512x512 RGBA
canvas = Image.new("RGBA", (512, 512), (0, 0, 0, 0))

# 1. Base out color
col_out = (49, 82, 123, 255) # color lejana / cielo base
base_bg = Image.new("RGBA", (512, 512), col_out)
canvas.paste(base_bg, (0, 0))

# 2. orig400 (sin jugadores si es posible, o base de pista)
orig400 = Image.open(ROMTOOLS / "orig400.png").convert("RGBA")
canvas.paste(orig400, (128, 128), orig400)

# 3. banda_alta_noche (512x42 en y=86..127)
if (FONDOS / "banda_alta_noche.png").exists():
    banda_alta = Image.open(FONDOS / "banda_alta_noche.png").convert("RGBA")
    # anclada en x=0, y=86
    canvas.paste(banda_alta, (0, 86), banda_alta)

# 4. muro_noche (filas mundo 206..382 -> y=334)
if (FONDOS / "muro_noche.png").exists():
    muro = Image.open(FONDOS / "muro_noche.png").convert("RGBA")
    canvas.paste(muro, (128, 128 + 206), muro)

# 5. cuna_noche (mundo x=288, y=48 -> mapa x=416, y=176)
if (FONDOS / "cuna_noche.png").exists():
    cuna = Image.open(FONDOS / "cuna_noche.png").convert("RGBA")
    canvas.paste(cuna, (128 + 288, 128 + 48), cuna)

# 6. cuna_alta_noche (mundo x=256, y=0 -> mapa x=384, y=128)
if (FONDOS / "cuna_alta_noche.png").exists():
    cuna_alta = Image.open(FONDOS / "cuna_alta_noche.png").convert("RGBA")
    canvas.paste(cuna_alta, (128 + 256, 128 + 0), cuna_alta)

# 7. juez_izq (mundo x=-73, y=0 -> mapa x=55, y=128)
if (SPRITES / "juez_izq_noche.png").exists():
    juez_izq = Image.open(SPRITES / "juez_izq_noche.png").convert("RGBA")
    canvas.paste(juez_izq, (128 - 73, 128 + 0), juez_izq)

# 8. juez silla (mundo x=251, y=47 -> mapa x=379, y=175)
if (SPRITES / "juez_noche.png").exists():
    juez = Image.open(SPRITES / "juez_noche.png").convert("RGBA")
    canvas.paste(juez, (128 + 251, 128 + 47), juez)

salida = FONDOS / "pista_512_noche.png"
canvas.save(salida)
print(f"pista_512_noche.png guardada exitosamente en {salida} ({canvas.size})")
