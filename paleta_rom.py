"""
paleta_rom.py - LA TABLA DE PALETAS DE LAS PISTAS, LEIDA DEL ROM.

EL HALLAZGO
===========
Buscando los colores MEDIDOS de la pista azul como BGR555, salen todos juntos
en una zona estrecha:

    0x0D0D33, 0x0D0D37   cesped cercano   ( 57, 90,132)
    0x0D0D35, 0x0D0D39   tramado cercano  ( 74, 90,107)
    0x0D0D4F             linea cercana    (181,181,198)
    0x0D0D53, 0x0D0D57   cesped lejano    ( 49, 82,123)
    0x0D0D55, 0x0D0D59   tramado lejano   ( 66, 82, 99)
    0x0D0D73, 0x0D0D77   cesped lejano    ( 49, 82,123)
    0x0D0D75, 0x0D0D79   tramado lejano   ( 66, 82, 99)

Y todos estan en offsets IMPARES, lo que significa que cada color ocupa CUATRO
bytes y que solo estoy acertando los dos bajos. O sea que es una tabla de
entradas de 4 bytes.

POR QUE IMPORTA
===============
Con esta tabla salen dos cosas que hasta ahora estaban puestas a ojo:

    - los colores REALES de las otras ocho pistas, que en court_view.gd estan
      inventados. Si las nueve pistas estan seguidas en el ROM, se leen todas.
    - el ORDEN de los colores, que es lo que dice que indice de paleta usa cada
      zona de la pista.

Y de ahi sale el tramado: si el cesped lejano y el tramado lejano estan en la
MISMA paleta, el tramado no es una textura sino un color mas de la misma
paleta, y la diferencia entre el tramado y el cesped esta en QUE TILE USA CADA
UNO. Eso reduce el problema a leer el mapa de tiles, que es lo que falta.

LO QUE HAY QUE TENER CUIDADO
============================
Que un color medido aparezca en el ROM no prueba que sea ESA paleta: un patron
de 2 bytes sale por casualidad unas cuantas veces en un megabyte. Lo que lo
convence es que SALGAN TODOS JUNTOS y a paso de 4 bytes. Eso ya no es
casualidad.
"""

from __future__ import annotations

from pathlib import Path

ROM = Path(r"R:\win\Smash Tennis (Europe).sfc")

ZONA = (0x0D0C00, 0x0D0E00)


def a5(v8: int) -> int:
    for v in range(32):
        if (v << 3) | (v >> 2) == v8:
            return v
    raise ValueError(str(v8))


def bgr555(rgb) -> int:
    r, g, b = (a5(c) for c in rgb)
    return (b << 10) | (g << 5) | r


def color_de_15(v: int) -> tuple:
    r = v & 0x1F
    g = (v >> 5) & 0x1F
    b = (v >> 10) & 0x1F
    return ((r << 3) | (r >> 2), (g << 3) | (g >> 2), (b << 3) | (b >> 2))


def main() -> None:
    rom = ROM.read_bytes()

    print("=" * 74)
    print("  LA TABLA DE PALETAS, VOLCADA")
    print("=" * 74)
    print("")
    print(f"  zona: 0x{ZONA[0]:06X} a 0x{ZONA[1]:06X}")
    print("")
    print("  Entradas de 4 bytes. Se prueban las tres cosas que pueden ser:")
    print("  que los 2 bytes bajos sean BGR555, que los 2 altos lo sean, o que")
    print("  el color sea de 4 bytes con los bytes sueltos.")
    print("")

    medidos = {
        (57, 90, 132): "cesped cercano",
        (74, 90, 107): "tramado cercano",
        (181, 181, 198): "linea cercana",
        (49, 82, 123): "cesped lejano",
        (66, 82, 99): "tramado lejano",
        (148, 148, 165): "linea lejana",
        (165, 165, 165): "cable de la red",
        (173, 140, 115): "arena (pista dura)",
    }

    base = ZONA[0]
    for i in range(0, ZONA[1] - ZONA[0], 4):
        e = rom[base + i: base + i + 4]
        if e[0] == 0 and e[1] == 0 and e[2] == 0 and e[3] == 0:
            continue
        # los dos bytes bajos como BGR555
        v15 = e[0] | (e[1] << 8)
        c15 = color_de_15(v15)
        # los dos altos
        v15a = e[2] | (e[3] << 8)
        c15a = color_de_15(v15a)
        # tres bytes sueltos
        c3 = (e[0], e[1], e[2])
        # 4 bytes como BGR888
        c4 = (e[0], e[1], e[2], e[3])

        etiquetas = []
        for c, h in ((c15, "BGR555"), (c15a, "2altos"), (c3, "3bytes")):
            for m, nombre in medidos.items():
                if c == m:
                    etiquetas.append(f"<== {nombre} ({h})")
        if etiquetas or True:
            print(f"  0x{base + i:06X}   {e.hex(' ')}   "
                  f"{c15}  {c15a}  {c3}   {' '.join(etiquetas)}")

    print("")
    print("=" * 74)
    print("  BUSCANDO LAS OCHO PISTAS RESTANTES")
    print("=" * 74)
    print("")
    print("  Si las nueve pistas estan seguidas, hay nueve grupos de colores y")
    print("  se distinguen por los que se repiten. Se listinga el byte alto")
    print("  (el azul de 15 bits) de cada entrada de la zona, que es lo que mas")
    print("  distingue entre unos colores y otros.")
    print("")
    print("     offset   byte alto (= azul de 5 bits)   16 bits bajos")
    for i in range(0, ZONA[1] - ZONA[0], 2):
        lo = rom[base + i]
        hi = rom[base + i + 1]
        v = lo | (hi << 8)
        r = v & 0x1F
        g = (v >> 5) & 0x1F
        b = (v >> 10) & 0x1F
        rgb = ((r << 3) | (r >> 2), (g << 3) | (g >> 2), (b << 3) | (b >> 2))
        et = ""
        for m, nombre in medidos.items():
            if rgb == m:
                et = f"  <== {nombre}"
        print(f"     0x{base + i:06X}   {hi:3d}   {v:04X}  = {str(rgb):20s}{et}")


if __name__ == "__main__":
    main()