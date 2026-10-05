"""
red.py - DONDE ESTA LA RED EN CADA IMAGEN, MEDIDO FILA A FILA.

La coincidencia pixel a pixel de la pista azul da 68,7% en Godot contra 77,2%
en el clon de pygame, y las franjas que peor salen son y=96..127, que es justo
donde esta la red. Antes de tocar nada hay que saber si la red esta en la fila
que debe, y eso se mide, no se supone.

EL METODO
=========
Se recorre la fila x=8 (dentro de la pista, pero lejos de los postes y de la
red de los jugadores) y se imprimen los cambios de color. En el original la red
es una franja gris sobre cesped azul, asi que los cambios son detectables; en el
clon pasa lo mismo. Con la lista de cambios de ambos se ve si estan alineadas y
si tienen el mismo grosor.

OJO CON LA REFERENCIA: el frame del original es del MODO ATRACCION y el clon es
una partida normal, asi que la pelota y los jugadores estan en otro sitio. Por
eso se mira la columna x=8, donde no hay jugador.
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image


def cambios_verticales(im: Image.Image, x: int, y0: int, y1: int) -> list:
    """Las filas donde cambia el color, en la columna x."""
    p = im.load()
    out = []
    prev = p[x, y0]
    out.append((y0, prev))
    for y in range(y0 + 1, y1):
        c = p[x, y]
        if c != prev:
            out.append((y, c))
            prev = c
    return out


def main() -> None:
    orig = Image.open(
        Path(r"K:\Documents\Proyecto predeterminado\romtools\orig400.png")
    ).convert("RGB")
    clon = Image.open(Path(sys.argv[1])).convert("RGB")

    print("=" * 70)
    print("  DONDE ESTA LA RED, MEDIDA EN LA COLUMNA x=8")
    print("=" * 70)
    print("")

    for nombre, im in (("ORIGINAL", orig), ("CLON GODOT", clon)):
        print(f"  {nombre}, cambios de color de y=90 a y=130 en x=8:")
        cs = cambios_verticales(im, 8, 90, 130)
        for y, c in cs:
            print(f"     y={y:3d}   {c}")
        print("")

    # ancho de la franja de la red: desde la columna central, que es donde la
    # red esta en el medio
    print("  en x=128 (centro de la pista), de y=95 a y=125:")
    print("")
    print("     y     ORIGINAL               CLON")
    po = orig.load()
    pc = clon.load()
    for y in range(95, 126):
        print(f"   {y:3d}     {str(po[128, y]):20s}  {str(pc[128, y])}")
    print("")

    # cuanto se extiende la red a lo ancho
    print("  EXTENSION HORIZONTAL DE LA FRANJA DE LA RED")
    print("")
    print("     (la fila donde la red es gris en el clon)")
    yo = next(
        (y for y in range(95, 126) if po[128, y][0] > 120 and po[128, y][2] > 120),
        None,
    )
    yc = next(
        (y for y in range(95, 126) if pc[128, y][0] > 120 and pc[128, y][2] > 120),
        None,
    )
    print(f"     original: la primera fila gris es y={yo}")
    print(f"     clon:     la primera fila gris es y={yc}")

    def ancho(im: Image.Image, y: int) -> tuple:
        p = im.load()
        xs = [x for x in range(256) if p[x, y][0] > 120 and p[x, y][2] > 120]
        return (min(xs), max(xs)) if xs else (None, None)

    if yo is not None:
        a = ancho(orig, yo)
        print(f"     original: la franja gris va de x={a[0]} a x={a[1]}")
    if yc is not None:
        b = ancho(clon, yc)
        print(f"     clon:     la franja gris va de x={b[0]} a x={b[1]}")


if __name__ == "__main__":
    main()