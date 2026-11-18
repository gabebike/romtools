"""
diff_filas.py - DECIR EXACTAMENTE QUE PIXELES FALLAN Y POR QUE.

El porcentaje global dice que algo va mal pero no dice que. Este script
clasifica cada pixel que NO coincide en una de estas categorias:

    linea mal puesta     el original tiene linea (claro) y el clon cesped
    cesped mal puesto    el clon tiene linea y el original cesped
    tono equivocado      los dos son cesped pero de distinto tono
    tramado sin hacer    el original es un color de tramado y el clon cesped
    otra cosa            todo lo demas

Y luego, por fila, cuenta de cada tipo. Eso es lo que hace falta para saber si
el fallo son las LINEAS (mal calibradas), los TONOS (mal calibrados) o el
TRAMADO (sin implementar).

CRITERIOS, MEDIDOS SOBRE EL ORIGINAL
===================================
    cesped lejos  ( 49, 82,123)
    cesped cerca  ( 57, 90,132)
    linea         cualquiera con los tres canales por encima de 130
                 (las lineas del original son (148,148,165) y (181,181,198))

Un canal por encima de 130 es un umbral, no una medida. Sirve para separar
"esto es una linea" de "esto es cesped", que es lo que hace falta para el
diagnostico; para los valores exactos estan las medidas de red.py.
"""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

from PIL import Image

ORIG = Path(r"R:\Documents\Proyecto predeterminado\romtools\orig400.png")

C_LARGO = (49, 82, 123)
C_CERCA = (57, 90, 132)


def es_linea(c) -> bool:
    return c[0] > 130 and c[1] > 130 and c[2] > 130


def es_cesped(c) -> bool:
    return c == C_LARGO or c == C_CERCA


def clasificar(o, c) -> str:
    if es_linea(o) and es_cesped(c):
        return "linea ausente en el clon"
    if es_cesped(o) and es_linea(c):
        return "linea de mas en el clon"
    if es_cesped(o) and es_cesped(c) and o != c:
        return "tono de cesped distinto"
    if not es_cesped(o) and not es_linea(o) and es_cesped(c):
        return "tramado del original sin hacer"
    if es_cesped(o) and not es_cesped(c) and not es_linea(c):
        return "el clon pone un color raro"
    return "otra cosa"


def main() -> None:
    orig = Image.open(ORIG).convert("RGB")
    clon = Image.open(Path(sys.argv[1])).convert("RGB")

    po = orig.load()
    pc = clon.load()

    total = Counter()
    por_fila = [Counter() for _ in range(224)]

    for y in range(224):
        for x in range(256):
            a = po[x, y]
            b = pc[x, y]
            if a == b:
                continue
            k = clasificar(a, b)
            total[k] += 1
            por_fila[y][k] += 1

    fallos = sum(total.values())
    print("=" * 70)
    print(f"  {fallos} pixeles que NO coinciden, de 57344 "
          f"({100.0 * fallos / 57344:.1f}% de error)")
    print("=" * 70)
    print("")
    print("  DE QUE SON:")
    for k, n in total.most_common():
        print(f"    {n:6d}  ({100.0 * n / max(1, fallos):5.1f}%)  {k}")
    print("")

    print("  POR FRANJAS DE 16 FILAS:")
    print("")
    print("     filas    total   linea+/-   tono    tramado   otra")
    for y0 in range(0, 224, 16):
        y1 = min(224, y0 + 16)
        c = Counter()
        for y in range(y0, y1):
            c.update(por_fila[y])
        t = sum(c.values())
        if t == 0:
            print(f"     {y0:3d}-{y1 - 1:3d}   {0:5d}")
            continue
        lin = (c["linea ausente en el clon"] + c["linea de mas en el clon"])
        print(f"     {y0:3d}-{y1 - 1:3d}   {t:5d}   {lin:8d}   "
              f"{c['tono de cesped distinto']:4d}   "
              f"{c['tramado del original sin hacer']:7d}   {c['otra cosa']:4d}")
    print("")

    # donde se concentran las lineas que faltan
    print("  LAS FILAS DONDE MAS LINEAS FALTAN:")
    filas_lin = sorted(
        range(224),
        key=lambda y: -(por_fila[y]["linea ausente en el clon"]
                        + por_fila[y]["linea de mas en el clon"]),
    )
    for y in filas_lin[:10]:
        n = por_fila[y]["linea ausente en el clon"]
        m = por_fila[y]["linea de mas en el clon"]
        print(f"     y={y:3d}   faltan {n:3d}   sobran {m:3d}")
    print("")
    print("  Y DONDE ESTAN, para ver si el lateral esta corrido:")
    y = filas_lin[0]
    faltan = [
        x for x in range(256)
        if es_linea(po[x, y]) and es_cesped(pc[x, y])
    ]
    sobran = [
        x for x in range(256)
        if es_cesped(po[x, y]) and es_linea(pc[x, y])
    ]
    if faltan:
        print(f"     en y={y}, donde el ORIGINAL tiene linea y el clon no: x={faltan}")
    if sobran:
        print(f"     en y={y}, donde el CLON tiene linea y el original no: x={sobran}")


if __name__ == "__main__":
    main()