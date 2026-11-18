"""
paletas9.py - LAS NUEVE PALETAS DE PISTA, LEIDAS DEL ROM.

LO QUE SE HA ENCONTRADO
=======================
Buscando los colores MEDIDOS de la pista azul como BGR555 de 15 bits (la
conversion del emulador es v8 = (v5<<3)|(v5>>2), comprobada con 7 valores), los
seis colores de la pista salen juntos, en offsets IMPARES, con una estructura
que no puede ser casualidad:

    0x0D0D31  0x001F            marcador
    0x0D0D33  ( 57, 90,132)     cesped cercano
    0x0D0D35  ( 74, 90,107)     tramado cercano
    0x0D0D37  ( 57, 90,132)     cesped cercano
    0x0D0D39  ( 74, 90,107)     tramado cercano
    0x0D0D3B  (123,123,123)  \
    0x0D0D3D  (115,115,115)   |
    0x0D0D3F  ( 99, 99, 99)    |  una rampa de grises
    0x0D0D41  ( 90, 90, 90)    |
    0x0D0D43  ( 74, 74, 74)   /
    0x0D0D45  (  0,255,132)
    0x0D0D47  (107,115, 90)  \
    0x0D0D49  ( 66, 82, 66)    |  otra rampa
    0x0D0D4B  ( 33, 49, 49)    |
    0x0D0D4D  (  0, 33, 33)   /
    0x0D0D4F  (181,181,198)     linea cercana
    0x0D0D51  0x001F            marcador
    0x0D0D53  ( 49, 82,123)     cesped lejano
    0x0D0D55  ( 66, 82, 99)     tramado lejano
    0x0D0D57  ( 49, 82,123)     cesped lejano
    0x0D0D59  ( 66, 82, 99)     tramado lejano
    0x0D0D67  (148,148,165)     linea lejana

EL HALLAZGO QUE IMPORTABA
========================
EL TRAMADO NO ES UNA TEXTURA. Es el SEGUNDO COLOR DE LA PALETA, y va pegado al
cesped. Los tiles del suelo alternan entre los dos. Eso explica por que el
tramado no tenia periodo en pantalla (lo hereda de la alternancia de tiles) y
por que en mi busqueda en el mundo salia al 100% en una sola clase de la
rejilla: dos clases, no una.

O sea que para pintar el tramado NO hace falta la VRAM del emulador: basta con
saber el patron de alternancia de tiles, que es lo que se mide aqui.

LO QUE HACE ESTE SCRIPT
=======================
Localiza los bloques de paleta y lista los nueve campos. En court_view.gd los
colores de las ocho pistas que no son la azul estan PUESTOS A OJOS, y eso es lo
que sale de aqui.

LA ESTRUCTURA DE LA TABLA
=========================
Los 0x001F que salen entre bloques son marcadores: (255,0,0) no es un color de
cesped ni de linea, es un centinela. Sirven para medir el tamano del bloque, que
es lo que hace falta para separar las nueve pistas.
"""

from __future__ import annotations

from pathlib import Path
from collections import Counter

ROM = Path(r"R:\win\Smash Tennis (Europe).sfc")

DESDE, HASTA = 0x0D0B00, 0x0D1600

# Los colores MEDIDOS en el emulador, para reconocer los bloques
MEDIDOS = {
    (49, 82, 123): "cesped_LEJOS",
    (57, 90, 132): "cesped_CERCA",
    (66, 82, 99): "tramado_LEJOS",
    (74, 90, 107): "tramado_CERCA",
    (148, 148, 165): "linea_LEJANA",
    (181, 181, 198): "linea_CERCANA",
    (165, 165, 165): "cable_red",
}


def rgb(v: int) -> tuple:
    r, g, b = v & 0x1F, (v >> 5) & 0x1F, (v >> 10) & 0x1F
    return ((r << 3) | (r >> 2), (g << 3) | (g >> 2), (b << 3) | (b >> 2))


def main() -> None:
    d = ROM.read_bytes()

    # todas las palabras de 16 bits, en los dos alineamientos
    for base in (0, 1):
        palabras = []
        i = DESDE + base
        while i + 1 < HASTA:
            palabras.append((i, d[i] | (d[i + 1] << 8)))
            i += 2

        print("=" * 74)
        print(f"  COLORES MEDIDOS ENCONTRADOS, alineamiento base {base}")
        print("=" * 74)
        print("")
        cnt = Counter()
        for off, v in palabras:
            c = rgb(v)
            if c in MEDIDOS:
                cnt[MEDIDOS[c]] += 1
        for k, n in cnt.most_common():
            print(f"     {k:20s} {n:4d} veces")
        print("")

        if base == 1:
            print("  TODAS LAS APARICIONES, con su desplazamiento:")
            print("")
            for off, v in palabras:
                c = rgb(v)
                if c in MEDIDOS:
                    print(f"     0x{off:06X}  {c}  {MEDIDOS[c]}")
            print("")

    # los centinelas 0x001F, que acotan los bloques
    print("=" * 74)
    print("  LOS CENTINELAS 0x001F (255,0,0), que separan los bloques")
    print("=" * 74)
    print("")
    sent = []
    i = DESDE + 1
    while i + 1 < HASTA:
        if (d[i] | (d[i + 1] << 8)) == 0x001F:
            sent.append(i)
        i += 2
    print(f"  {len(sent)} centinelas entre 0x{DESDE:06X} y 0x{HASTA:06X}")
    print("")
    print("     offset      desde el anterior")
    for k, s in enumerate(sent):
        delta = s - sent[k - 1] if k else 0
        print(f"     0x{s:06X}   {delta:5d}" + ("   <-- el primero" if k == 0 else ""))
    print("")
    print("  El tamano de bloque se ve en las diferencias entre centinelas. Si son")
    print("  regulares, el bloque es de un tamano fijo y se puede aplicar a las")
    print("  nueve pistas aunque no sepamos donde acaba cada una.")
    print("")
    dif = Counter(sent[k + 1] - sent[k] for k in range(len(sent) - 1))
    print("     diferencias entre centinelas consecutivos:")
    for k, n in dif.most_common(12):
        print(f"        {k:5d} bytes   {n:4d} veces")


if __name__ == "__main__":
    main()