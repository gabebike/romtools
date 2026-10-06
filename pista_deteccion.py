"""
pista_deteccion.py - QUE PISTA ESTA EN PANTALLA, LEIDA DE LA PANTALLA.

POR QUE NO DE LA CGRAM
======================
La sonda anterior (azul.lua) buscaba los SEIS colores medidos de la pista azul
en la CGRAM, y no los ha encontrado en 100 s. Y no es que el juego no haya
llegado: es que la CGRAM de la pista verde (m7vram/cgram.bin) tiene
(0,57,107) y (0,24,57) que se le parecen pero no son ( 49, 82,123) ni
( 66, 82, 99).

O sea que LA CGRAM no sirve para distinguir pistas. Y hay una razon de fondo:
la CGRAM del PPU solo tiene 8 paletas de 4 colores, y el cesped de la pista usa
DOS tonos mas el tramado, mas la linea. Con 4 colores por paleta no caben la
pista entera, asi que el juego tiene que estar cambiando de paleta segun la zona,
y una CGRAM instantanea es la de un momento, no la de la pista entera.

ASI QUE LO QUE SE PUEDE COMPARAR ES LA PANTALLA
===============================================
La pantalla es lo unico que se puede comparar directamente con lo medido, porque
los colores de la pantalla SON los de la pantalla. Y ya se sabe lo que hay que
buscar:

    ( 57, 90,132)   cesped cercano,16405 px en la mitad de cerca
    ( 74, 90,107)   tramado cercano, 1409 px
    (181,181,198)   linea cercana,      859 px

Y para las otras ocho pistas hay una forma de saber que es cada cual sin tener
el frame de referencia: los colores del cesped de CUALQUIER pista tienen la
forma de un color dominante con un tramado un poco mas oscuro y desaturado. Y
el fondo de cada pista es distinto.

LO QUE HACE ESTE SCRIPT
=======================
Dada una captura de pantalla, dice que pista parece, con la evidencia. Y avisa
si es la azul, que es la que tiene los numeros medidos.

NO ADIVINA NADA. Si no encuentra ninguno de los colores de cesped que
sabe, lo dice, y en vez de inventar un nombre pone "cogido verde de la imagen,
que no es ninguno de los que hay catalogados".
"""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

from PIL import Image

# Los colores MEDIDOS en el emulador, del frame de referencia. Son el unico dato
# fia ble que hay: medidas de pantalla, no de paleta.
MEDIDOS = {
    "AZUL": {
        "cesped_lejos": (49, 82, 123),
        "cesped_cerca": (57, 90, 132),
        "tramado_lejos": (66, 82, 99),
        "tramado_cerca": (74, 90, 107),
        "linea_lejana": (148, 148, 165),
        "linea_cercana": (181, 181, 198),
    },
}


def cargar(ruta: Path) -> Image.Image:
    im = Image.open(ruta).convert("RGB")
    return im


def colores_frecuentes(im: Image.Image, n: int = 12) -> Counter:
    return Counter(im.getdata())


def clasificar(im: Image.Image) -> None:
    cnt = colores_frecuentes(im)
    total = 256 * 224

    print("  LOS 14 COLORES MAS FRECUENTES DE LA IMAGEN")
    print("")
    print("     color                veces    % del total")
    for c, n in cnt.most_common(14):
        print(f"     {str(c):20s} {n:7d}   {100.0 * n / total:5.2f}%")
    print("")

    print("  BUSCANDO LOS COLORES MEDIDOS DE LA PISTA AZUL")
    print("")
    print("     color              nombre            veces    encontrado")
    todo_ok = True
    for nombre, col in MEDIDOS["AZUL"].items():
        n = cnt.get(col, 0)
        pct = 100.0 * n / total
        ok = n > 30
        if not ok:
            todo_ok = False
        print(f"     {str(col):20s} {nombre:14s} {n:7d}   "
              f"{'SI' if ok else 'no'}")
    print("")

    if todo_ok:
        print("  ES LA PISTA AZUL, y esta es la imagen de referencia buena.")
        print("  Con esto se puede:")
        print("    - sacar los TILES de la pista, que es lo que falta para el")
        print("      tramado y para el pixel a pixel")
        print("    - comparar el render del clon con esta, y no con orig400.png,")
        print("      que resulto ser de la pista VERDE")
        return

    print("  NO es la pista azul. Vamos a ver cual es.")
    print("")
    # el color dominante de la mitad inferior, que es el cesped
    px = im.load()
    cesped = Counter()
    fondo = Counter()
    for y in range(130, 215):
        for x in range(30, 240):
            cesped[px[x, y]] += 1
    for y in range(0, 38):
        for x in range(30, 240):
            fondo[px[x, y]] += 1

    print("     el color DOMINANTE en la zona del cesped:")
    dom, n = cesped.most_common(1)[0]
    print(f"       {dom}   {n} veces   ({100.0 * n / sum(cesped.values()):.1f}%)")
    print()
    print("     y los cinco siguientes, que son el tramado y las lineas:")
    for c, k in cesped.most_common(6)[1:]:
        print(f"       {c}   {k} veces")
    print()
    print(f"     el color del FONDO arriba del todo: "
          f"{fondo.most_common(1)[0][0]}")
    print()

    # deducir el tono del cesped
    r, g, b = dom
    if g > r and g > b:
        nombre = "VERDE"
    elif b >= r and b >= g:
        nombre = "AZUL"
    elif r > g and r > b:
        nombre = "MARRON o ROJO"
    elif r > 100 and g > 100 and b > 100:
        nombre = "CLARO (arena o playa)"
    else:
        nombre = "INDETERMINADO"
    print(f"  POR EL TONO DOMINANTE: {nombre}")
    print()
    print("  OJO: esto es una lectura del color dominante, no una")
    print("  identificacion. Para saber QUE pista es de las nueve haria")
    print("  falta un fotograma de cada una, y de las ocho que no son la azul")
    print("  no hay ninguno medido.")
    print()
    print("  LO QUE SI SE PUEDE DECIR: que el clon tiene que pintar esta")
    print("  imagen para poder compararla, y que si el usuario entra en la")
    print("  azul se podran comparar los seis colores de verdad.")


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("uso: python pista_deteccion.py <captura.png>")
    ruta = Path(sys.argv[1])
    if not ruta.is_file():
        raise SystemExit(f"no existe {ruta}")
    print("=" * 74)
    print("  QUE PISTA ESTA EN ESTA CAPTURA")
    print("=" * 74)
    print("")
    print(f"  {ruta}")
    print("")
    im = cargar(ruta)
    print(f"  resolucion: {im.size}")
    print("")
    clasificar(im)


if __name__ == "__main__":
    main()