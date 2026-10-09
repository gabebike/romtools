#!/usr/bin/env python3
"""Mira una captura del original en ASCII para saber donde estan las cosas.

Uso:
    python mirar.py ruta.png [filas]

Pinta la imagen con 4 niveles de gris, para localizar la linea de fondo, los
laterales de la pista, la red y el publico, que son las referencias estaticas
con las que se mide el paneo.
"""

from __future__ import annotations

import sys

import numpy as np
from PIL import Image

RATOS = " .:-=+*#%@"


def main() -> int:
    path = sys.argv[1]
    nfilas = int(sys.argv[2]) if len(sys.argv) > 2 else 56
    img = np.asarray(Image.open(path).convert("RGB")).astype(int)
    h, w = img.shape[:2]
    print(f"{path}  {w}x{h}")
    lum = img.sum(axis=2) / 3.0
    bloque = h / nfilas
    for i in range(nfilas):
        a = int(i * bloque)
        b = max(a + 1, int((i + 1) * bloque))
        fila = lum[a:b].mean(axis=0)
        paso = max(1, w // 128)
        chars = []
        for j in range(0, w, paso):
            v = float(fila[j:j + paso].mean())
            k = int(np.clip(v / 255.0 * (len(RATOS) - 1), 0, len(RATOS) - 1))
            chars.append(RATOS[k])
        print(f"{a:4d} |{''.join(chars)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
