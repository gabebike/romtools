#!/usr/bin/env python3
"""Saca ampliadas las zonas de los bordes izquierdo y derecho de las tres
imagenes (original, captura guardada, captura de hoy) para ver QUE hay ahi.

Uso:
    python bordes_zoom.py
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image

AQUI = Path(__file__).resolve().parent
Z = 10

# (nombre, x0, x1, y0, y1)
ZONAS = [
    ("izq", 0, 10, 90, 125),
    ("der", 246, 256, 76, 125),
]
IMAGENES = [
    ("original", AQUI / "orig400.png"),
    ("guardada", AQUI / "salida" / "captura_godot_256.png"),
    ("hoy", AQUI / "salida" / "captura_proj_256.png"),
]


def main() -> int:
    for zname, x0, x1, y0, y1 in ZONAS:
        w, h = (x1 - x0) * Z, (y1 - y0) * Z
        lienzo = Image.new("RGB", (len(IMAGENES) * (w + 8) + 8, h + 24), (30, 30, 30))
        x = 8
        for nombre, ruta in IMAGENES:
            im = Image.open(ruta).convert("RGB").crop((x0, y0, x1, y1))
            im = im.resize((w, h), Image.NEAREST)
            lienzo.paste(im, (x, 20))
            x += w + 8
        salida = AQUI / "salida" / f"zoom_borde_{zname}.png"
        lienzo.save(salida)
        print(f"{salida}  ({lienzo.size[0]}x{lienzo.size[1]})  "
              f"columnas {x0}..{x1 - 1}  filas {y0}..{y1 - 1}  "
              f"en orden: original | guardada | hoy")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
