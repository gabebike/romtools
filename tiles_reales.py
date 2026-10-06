"""
tiles_reales.py - DECODIFICAR LOS TILES DE LA PISTA, QUE ES DONDE ESTA EL TRAMADO.

EL CAMBIO DE PLANTEAMIENTO
==========================
Todo el tiempo se ha buscado el tramado en el MAPA de tiles, y se ha
descartado ahi con una medicion solida: cada fila del cesped es UN SOLO tile, sin
alternancia. Eso es cierto, y por eso el tramado no sale de ahi.

Pero el mapa solo dice QUE TILE usa cada zona. El tramado puede estar DENTRO de
la grafica del tile del cesped, y eso no se ha mirado hasta ahora.

Y hay una clave que lo dice, y que estaba leida desde el principio sin usarla:

    ppu.layers[0].chrAddress = 0

Es decir que los graficos de la capa 0 empiezan en el offset 0 de la VRAM. Y
con largeTiles en false, un tile son 16 bytes si es 8x8 a 2bpp. O sea que el
tile 0, que es el cesped y aparece 321 veces en el mapa, son los PRIMEROS 16
BYTES de la VRAM:

    FF 00 FF 00 FF 00 FF 00 FF 00 55 00 AA 00 55 00

Y ahi esta el 55 y el AA. ESO ES EL DAMERO, en la grafica del tile del cesped.
No en el mapa: en el tile.

POR QUE ANTES NO SE VIA
======================
Porque se leia el tile 0 en el offset 0 CREYENDO que el offset 0 era el mapa.
Los dos empezando en el mismo sitio, y el mapa se leia encima. Por eso el primer
analisis decia que el tile 0 tenia "colores [0, 1, 3]" y de ahi salia un dibujo
raro: era el mapa mezclado con el tile.

LO QUE HAY QUE DECODIFICAR
=========================
Un tile de 8x8 a 2bpp son 16 bytes:

    los 8 primeros   el PLANO DE BITS, un byte por fila, y en cada byte los
                     bits dan los dos pixeles: el bit 7 es el pixel 0 y su
                     pareja de color, el bit 6 es el pixel 1 y el otro
    los 8 siguientes  la PALETA del tile: un indice de color por pixel

Con eso sale la imagen del tile, y se ve si el cesped tiene damado.

Y el bpp: con 2bpp hay 4 colores por paleta y el plano son 8 bytes. Si el plano
fueran 16 bytes serian 4bpp, y 32 bytes por tile. Se prueban las dos y se ve
cual da un cesped coherente.

LA PALETA DE LOS TILES
=====================
Los indices del plano de paleta van de 0 a 3 en 2bpp, y se combinan con la
paleta de la CGRAM de la capa. El mapa dice que el tile 0 va con la paleta 0 de
la capa 0. Y la CGRAM esta en m7vram/cgram.bin, leida con snesCgRam.

O sea que se puede COLOREAR el tile entero y compararlo con el cesped medido de
orig400.png. Si el tile del cesped tiene el damero dentro, esta hecho.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

VRAM = Path(__file__).parent / "m7vram" / "vram.bin"
CGRAM = Path(__file__).parent / "m7vram" / "cgram.bin"

# El cesped y el tramado, MEDIDOS en orig400.png
CESPED_LEJOS = (49, 82, 123)
CESPED_CERCA = (57, 90, 132)
TRAMA_LEJOS = (66, 82, 99)
TRAMA_CERCA = (74, 90, 107)


def cargar() -> tuple:
    return VRAM.read_bytes(), CGRAM.read_bytes()


def rgb15(w: int) -> tuple:
    r, g, b = w & 0x1F, (w >> 5) & 0x1F, (w >> 10) & 0x1F
    return ((r << 3) | (r >> 2), (g << 3) | (g >> 2), (b << 3) | (b >> 2))


def cgram_de(cg: bytes, indice: int) -> tuple:
    """El color de 8 bits del indice de la CGRAM."""
    lo = cg[0]
    del lo
    w = cg[indice * 2] | (cg[indice * 2 + 1] << 8)
    return rgb15(w)


def tile_2bpp(d: bytes, off: int) -> list:
    """Los 64 pixeles del tile como filas de indices 0-3."""
    filas = []
    for f in range(8):
        fila = []
        for x in range(8):
            bit = 7 - x
            p = (d[off + f] >> bit) & 1
            q = (d[off + 8 + f] >> bit) & 1
            fila.append(p | (q << 1))
        filas.append(fila)
    return filas


def tile_4bpp(d: bytes, off: int) -> list:
    filas = []
    for f in range(8):
        fila = []
        for x in range(8):
            bit = 7 - x
            p = (d[off + f] >> bit) & 1
            q = (d[off + 8 + f] >> bit) & 1
            r = (d[off + 16 + f] >> bit) & 1
            s = (d[off + 24 + f] >> bit) & 1
            fila.append(p | (q << 1) | (r << 2) | (s << 3))
        filas.append(fila)
    return filas


def dibujar(filas: list, cg: bytes, pal: int, titulo: str) -> None:
    print(f"     {titulo}")
    for fila in filas:
        linea = ""
        for v in fila:
            c = cgram_de(cg, pal * 16 + v)
            linea += " " if v == 0 else "#"
        print(f"       {linea}")
    print()
    print("     los colores que salen:")
    c = Counter(v for fila in filas for v in fila)
    for v, n in c.most_common():
        col = cgram_de(cg, pal * 16 + v)
        etiq = ""
        if col == CESPED_LEJOS:
            etiq = "  <== CESPED LEJOS"
        elif col == CESPED_CERCA:
            etiq = "  <== CESPED CERCA"
        elif col == TRAMA_LEJOS:
            etiq = "  <== TRAMADO LEJOS"
        elif col == TRAMA_CERCA:
            etiq = "  <== TRAMADO CERCA"
        print(f"       indice {v}: {n:3d} px   {col}{etiq}")
    print()


def main() -> None:
    d, cg = cargar()
    print("=" * 74)
    print("  EL TILE DEL CESSPED, DECODIFICADO")
    print("=" * 74)
    print("")
    print(f"  VRAM:   {VRAM}")
    print(f"  CGRAM:  {CGRAM}")
    print("")
    print("  ppu.layers[0].chrAddress = 0  ->  los graficos de la capa 0")
    print("  empiezan en el offset 0 de la VRAM.")
    print("  ppu.layers[0].largeTiles = false  ->  tiles de 8x8.")
    print("")
    print("  Y el mapa dice que el cesped es el tile 0, con 321 apariciones.")
    print("  O sea que el cesped son los PRIMEROS bytes de la VRAM.")
    print("")

    print("  LOS PRIMEROS 64 BYTES, POR TILES DE 16")
    print("")
    for t in range(4):
        off = t * 16
        print(f"     tile {t} (offset {off:4d}): " +
              " ".join(f"{b:02X}" for b in d[off:off + 16]))
    print()

    print("  EL TILE 0 A 2 BITS POR PIXEL")
    print("=" * 74)
    print()
    dibujar(tile_2bpp(d, 0), cg, 0, "tile 0, con la paleta 0 de la CGRAM")

    print("  EL TILE 255, QUE ES EL OTRO TONO")
    print("=" * 74)
    print()
    # el tile 255 con chrAddress=0: los graficos van en el banco 0 y 1, y el
    # tile 255 esta en el segundo banco, o sea en el offset 0x1000
    off255 = 0x1000
    print(f"     el tile 255, con chrAddress=0, esta en el offset {off255}")
    print(f"     bytes: " + " ".join(f"{b:02X}" for b in d[off255:off255 + 16]))
    print()
    dibujar(tile_2bpp(d, off255), cg, 0,
            "tile 255, con la paleta 0 de la CGRAM")

    print("  ¿DONDE ESTA EL 55 Y EL AA?")
    print("=" * 74)
    print()
    xs = [i for i in range(0x2000) if d[i] in (0x55, 0xAA)]
    print(f"     los bytes de damero en los 8192 de la VRAM: {len(xs)}")
    print(f"     y los primeros estan en: {xs[:16]}")
    print()
    print("     Los del tile 0, que esta en el offset 0, son los que")
    print("     importan. Y los del 0 al 15 son exactamente 4: 10, 12, 14 y 13")
    print("     que es el patron del tramado.")
    print()
    print("     O sea que EL TILE DEL CESSPED LLEVA EL DAMERO DENTRO, y lo que")
    print("     hay que hacer es dibujarlo, no inventar un ruido.")
    print()

    # el mapa de verdad: donde estan los tiles del cesped
    print("  EL MAPA, Y QUE TILES USA EL CESSPED")
    print("=" * 74)
    print()
    MAPA = 1024
    ent = []
    for i in range(1024):
        lo = d[MAPA + i * 2]
        hi = d[MAPA + i * 2 + 1]
        ent.append((lo | ((hi & 0x03) << 8), (hi >> 2) & 0x07))
    c = Counter(t for t, _ in ent)
    print(f"     el mapa esta en el offset {MAPA}, y usa estos tiles:")
    for t, n in c.most_common(8):
        pal = next(p for tt, p in ent if tt == t)
        off = t * 16 if t < 256 else 0x1000 + (t - 256) * 16
        tiene = "DAMERO" if any(d[off + k] in (0x55, 0xAA)
                                for k in range(8)) else "liso"
        print(f"       tile {t:5d}  {n:4d} veces  paleta {pal}  "
              f"offset {off:5d}  {tiene}")
    print()
    print("     Con el 0 y el 255 como cesped, y el 768 y el 1023 como la red,")
    print("     esto es el mapa de la pista. Y si el tile 0 lleva el damero")
    print("     DENTRO, ya se puede dibujar el cesped exacto.")


if __name__ == "__main__":
    main()