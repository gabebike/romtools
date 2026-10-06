"""
lineas.py - DONDE ESTAN LAS LINEAS, FILA A FILA, EN EL ORIGINAL Y EN EL CLON.

POR QUE ESTE SCRIPT
===================
El mapa de error, con el agujero del fondo ya arreglado, deja 8.391 px de error
y dice que las lineas son 742 de ellos:

    linea cerca  ->  cesped cerca     396 px
    linea lejos  ->  cesped lejos     346 px

O sea que el original tiene linea donde el clon tiene cesped: ALGUNAS LINEAS
FALTAN ENTERAS, no son un error de un pixel. Eso es un dato que cambia el
trabajo, asi que hay que ver cuales.

Y HAY UN AVISO EN EL CODIGO QUE NO CUADRA
=========================================
En court_view.gd pone que las correcciones de fila ya estan medidas:

    fondo lejano    el original lo tiene en la fila 47, la proyeccion da 46
    servicio lejos  el original en 78, la proyeccion da 77
    servicio cerca  el original en 163-164, la proyeccion da 162
    fondo cercano   el original en 205-206, la proyeccion da 205

Y hay una tabla, AJUSTE_FILA, que corrige las tres primeras. Si esa tabla esta
bien, las lineas deberian coincidir. Si no coinciden, o la tabla esta mal, o la
linea que falla es OTRA: las de LATERAL de simples, que no estan en la tabla,
o la central de saque.

ASI QUE ESTE SCRIPT DICE CUAL. Y NO ADIVINA: cuenta pixel a pixel.
"""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

from PIL import Image

ORIG = Path(r"K:\Documents\Proyecto predeterminado\romtools\orig400.png")

LINEA_LEJOS = (148, 148, 165)
LINEA_CERCA = (181, 181, 198)


def perfil_lineas(p, y0: int, y1: int) -> list:
    """Cuantos pixeles de linea hay en cada fila, y en que columnas."""
    out = []
    for y in range(y0, y1 + 1):
        cols = [x for x in range(256)
                if p[x, y] in (LINEA_LEJOS, LINEA_CERCA)]
        out.append((y, len(cols), cols))
    return out


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("uso: python lineas.py <captura.png>")
    cap = Path(sys.argv[1])
    a = Image.open(ORIG).convert("RGB").load()
    b = Image.open(cap).convert("RGB").load()

    print("=" * 74)
    print("  LAS LINEAS, FILA A FILA")
    print("=" * 74)
    print("")
    print(f"  original: {ORIG.name}")
    print(f"  clon:     {cap.name}")
    print("")

    # las cinco lineas mas el net. Se recorren franjas anchas para no perderlas.
    franjas = [
        ("fondo LEJANO", 40, 55),
        ("servicio LEJOS", 70, 85),
        ("la RED", 100, 122),
        ("servicio CERCA", 155, 172),
        ("fondo CERCANO", 198, 212),
    ]

    for nombre, y0, y1 in franjas:
        print(f"  --- {nombre} ---")
        print("")
        print("     fila   ORIGINAL px  columnas        CLON px  columnas")
        print("")
        for y in range(y0, y1 + 1):
            ca = [x for x in range(256) if a[x, y] in (LINEA_LEJOS, LINEA_CERCA)]
            cb = [x for x in range(256) if b[x, y] in (LINEA_LEJOS, LINEA_CERCA)]
            marca = ""
            if len(ca) != len(cb):
                marca = "   <-- DISTINTO"
            ca_s = ",".join(str(x) for x in ca[:14])
            cb_s = ",".join(str(x) for x in cb[:14])
            if ca or cb or True:
                print(f"     {y:4d}   {len(ca):9d}  {ca_s:15s} {len(cb):7d}  "
                      f"{cb_s:15s}{marca}")
        print()

    # ---- los laterales de simples, que NO estan en la tabla de correcciones
    print("  LOS LATERALES DE SIMPLES, QUE NO ESTAN EN LA TABLA")
    print("  --------------------------------------------------")
    print("")
    print("  Se buscan los pixeles de linea en las columnas, fila a fila, y")
    print("  se ven los saltos: el lateral de simples es una recta en la")
    print("  pantalla, asi que su columna solo puede cambiar a saltos.")
    print()
    for etiqueta, xr in (("izquierdo", range(0, 110)),
                         ("derecho", range(146, 256))):
        print(f"     lateral {etiqueta}:")
        prev = None
        for y in range(48, 210):
            ca = [x for x in xr if a[x, y] in (LINEA_LEJOS, LINEA_CERCA)]
            cb = [x for x in xr if b[x, y] in (LINEA_LEJOS, LINEA_CERCA)]
            # la columna mediana de los pixeles de linea, que es el lateral
            if not ca and not cb:
                continue
            ma = ca[len(ca) // 2] if ca else -1
            mb = cb[len(cb) // 2] if cb else -1
            if ma != mb:
                print(f"        fila {y:3d}   original x={ma:4d}   "
                      f"clon x={mb:4d}   diferencia {mb-ma:+d}")
        print()

    # ---- las marcas de saque y la central, que son verticales
    print("  LAS VERTICALES: central de saque y marcas")
    print("  ----------------------------------------")
    print()
    for nombre, y0, y1 in (("central lejos", 78, 110),
                           ("central cerca", 110, 163),
                           ("marca lejos", 160, 170),
                           ("marca cerca", 160, 170)):
        ca = [x for x in range(256)
              if any(a[x, y] in (LINEA_LEJOS, LINEA_CERCA)
                     for y in range(y0, y1))]
        cb = [x for x in range(256)
              if any(b[x, y] in (LINEA_LEJOS, LINEA_CERCA)
                     for y in range(y0, y1))]
        print(f"     {nombre}:  original en x = {sorted(set(ca))[:12]}")
        print(f"     {' '*len(nombre)}   clon     en x = {sorted(set(cb))[:12]}")
    print()

    # ---- un resumen de donde fails cada linea
    print("  EL RESUMEN: CUANTOS PIXELES DE LINEA FALLAN")
    print("  ============================================")
    print()
    fallos = Counter()
    for y in range(224):
        for x in range(256):
            ca, cb = a[x, y], b[x, y]
            if ca in (LINEA_LEJOS, LINEA_CERCA) and \
                    cb not in (LINEA_LEJOS, LINEA_CERCA):
                if 40 <= y <= 55:
                    z = "fondo LEJANO"
                elif 70 <= y <= 85:
                    z = "servicio LEJOS"
                elif 155 <= y <= 172:
                    z = "servicio CERCA"
                elif 198 <= y <= 212:
                    z = "fondo CERCANO"
                else:
                    z = "otro"
                fallos[z] += 1
    for z, n in fallos.most_common():
        print(f"     {z:18s} {n:5d} px de linea que el clon NO pone")
    print()
    print(f"     total {sum(fallos.values())} px")
    print()
    print("     Y si el clon pone linea donde el original NO:")
    sobra = 0
    for y in range(224):
        for x in range(256):
            if b[x, y] in (LINEA_LEJOS, LINEA_CERCA) and \
                    a[x, y] not in (LINEA_LEJOS, LINEA_CERCA):
                sobra += 1
    print(f"     {sobra} px de linea de mas")


if __name__ == "__main__":
    main()