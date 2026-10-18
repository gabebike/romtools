# -*- coding: utf-8 -*-
"""Recorta una region de un PNG y la escala con NEAREST (para mirar poses).

USO:  python zoom.py ruta.png x0 y0 x1 y1 esc salida.png
"""
import sys
from pathlib import Path

from PIL import Image


def main():
    src = Path(sys.argv[1])
    x0, y0, x1, y1, esc = (int(v) for v in sys.argv[2:7])
    out = Path(sys.argv[7])
    im = Image.open(src).convert("RGB").crop((x0, y0, x1, y1))
    im = im.resize((im.width * esc, im.height * esc), Image.NEAREST)
    im.save(out)
    print("escrito:", out, im.size)


if __name__ == "__main__":
    main()
