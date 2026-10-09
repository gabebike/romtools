#!/usr/bin/env python3
"""Redimensiona la captura de Godot (768x672) a la ventana de referencia.

El cotejo pixel a pixel se hace a 256x224, que es la resolucion de referencia
del original, y el reescalado tiene que ser NEAREST: con cualquier filtro
suave los bordes de las lineas se mezclan y el cotejo deja de medir lo que
tiene que medir.

Uso:
    python redim_captura.py              (captura_godot.png -> _256.png)
    python redim_captura.py <entrada> <salida>
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

AQUI = Path(__file__).resolve().parent
ENTRADA = AQUI / "salida" / "captura_godot.png"
SALIDA = AQUI / "salida" / "captura_godot_256.png"


def main() -> int:
    src = Path(sys.argv[1]) if len(sys.argv) > 2 else ENTRADA
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else SALIDA
    if not src.is_file():
        print(f"no existe {src}")
        return 1
    im = Image.open(src).convert("RGB")
    if im.size == (256, 224):
        im.save(dst)
        print(f"{src.name} ya era 256x224, copiado a {dst}")
        return 0
    im.resize((256, 224), Image.NEAREST).save(dst)
    print(f"{src.name} {im.size} -> {dst.name} (256, 224) NEAREST")
    return 0


if __name__ == "__main__":
    sys.exit(main())
