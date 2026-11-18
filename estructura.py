"""
estructura.py - LA ESTRUCTURA DE FILAS DEL ORIGINAL, PARA COPIARLA.

diff_filas.py ha dicho que las lineas del clon estan corridas en vertical: la
de fondo cercano la pone en y=204 y el original la tiene en y=206; la de fondo
lejano en 45 y el original en 47. Y en y=206 el original tiene linea de x=0 a
x=255, es decir de TODO el ancho, no solo del ancho de la pista.

Eso son dos correcciones distintas y las dos hay que medirlas, no adivinarlas:

    1. la ALTURA de cada linea, que es el margen vertical de la ventana
    2. el ANCHO de la linea de fondo, que en el original es la pantalla entera

Este script imprime las transiciones de color del original en cuatro columnas
repartidas (x=6, x=64, x=128, x=250) para las filas de cada linea, de forma que
se vea donde empieza y donde acaba CADA una, y de paso si se cruzan.

    x=6    el borde izquierdo de la pantalla, fuera de la pista
    x=64   dentro de la pista, a la izquierda
    x=128  el centro
    x=250  el borde derecho, fuera de la pista

Con las cuatro columnas juntas se distingue "la linea baja en toda la pantalla"
de "la linea solo baja dentro de la pista", que es justo la confusion que hay
que deshacer.
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

ORIG = Path(r"R:\Documents\Proyecto predeterminado\romtools\orig400.png")

COLUMNAS = [6, 64, 128, 250]

# las franjas donde se espera una linea, por lo medido antes
FRANJAS = [
    (40, 52, "fondo lejano"),
    (72, 84, "linea de servicio lejos"),
    (100, 104, "por encima de la red"),
    (118, 124, "por debajo de la red"),
    (158, 170, "linea de servicio cerca"),
    (198, 212, "fondo cercano"),
]


def main() -> None:
    orig = Image.open(ORIG).convert("RGB")
    clon = Image.open(Path(sys.argv[1])).convert("RGB") if len(sys.argv) > 1 else None
    po = orig.load()

    print("=" * 74)
    print("  ESTRUCTURA DE FILAS DEL ORIGINAL")
    print("=" * 74)
    print("")
    print("  Se imprime solo donde el color CAMBIA, en cuatro columnas.")
    print("  Columnas:  x=6 (borde izq.)   x=64 (pista izq.)"
          "   x=128 (centro)   x=250 (borde der.)")
    print("")

    for y0, y1, nombre in FRANJAS:
        print(f"  --- {nombre}, filas {y0} a {y1 - 1} ---")
        # el color de partida de cada columna, un poco antes del rango
        base = {}
        for x in COLUMNAS:
            base[x] = po[x, max(0, y0 - 1)]
        cambios = []
        for y in range(y0, y1):
            for x in COLUMNAS:
                c = po[x, y]
                if c != base[x]:
                    cambios.append((y, x, base[x], c))
                    base[x] = c
        if not cambios:
            print("     (sin cambios en este rango)")
        for y, x, antes, ahora in cambios:
            print(f"     y={y:3d}  x={x:3d}   {antes}  ->  {ahora}")
        print("")

    if clon is not None:
        pc = clon.load()
        print("=" * 74)
        print("  LO MISMO EN EL CLON, PARA COMPARAR")
        print("=" * 74)
        for y0, y1, nombre in FRANJAS:
            print(f"  --- {nombre}, filas {y0} a {y1 - 1} ---")
            base = {}
            for x in COLUMNAS:
                base[x] = pc[x, max(0, y0 - 1)]
            for y in range(y0, y1):
                for x in COLUMNAS:
                    c = pc[x, y]
                    if c != base[x]:
                        print(f"     y={y:3d}  x={x:3d}   {base[x]}  ->  {c}")
                        base[x] = c
            print("")


if __name__ == "__main__":
    main()