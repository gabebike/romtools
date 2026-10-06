"""
tiles_buscar.py - BUSCAR EN LA VRAM EL TILE QUE ES EL TRAMADO.

POR QUE
=======
El tramado son 4.263 px, el 7,4% de la imagen, y es el 49% de todo el error que
queda. Despues de arreglar el agujero del fondo (74,8% -> 85,4%) es lo unico que
importa de verdad.

Lo que se ha medido hasta ahora:
  - no es un damero de 1 px
  - no es una fila de tramado cada 8, 16 ni 32 px: se probaron rejillas con
    todos los desplazamientos y la mejor separacion fue del 27%
  - no es una regla de paridad sobre x, z, x+z, x-z: lo mejor llego al 65,6%
  - la autocorrelacion en pantalla da un 34,7% en dx=16, y NADA en el mundo

Y esto ultimo es lo importante: el patron se parece mas a un periodico que a un
ruido en la pantalla, pero no es un periodico. Y si fuera una textura pegada al
mundo, la autocorrelacion en metros habria dado algo. No dio nada.

O sea que el tramado sale de un TILE, y la celda de Modo 7 se re-muestrea al
proyectarla, que es justo lo que produce un patron cuasi-periodico en pantalla y
nada en el mundo.

QUE HACE ESTE SCRIPT
====================
    1. Decodifica los 256 tiles de la VRAM, en 8 bits y en 4 bits
    2. Pinta los que tienen una densidad cercana al 7,4%, que es la del tramado
    3. Mira si alguno es un patron que al RE-MUESTRAR pueda dar los guiones
       cortos que se ven en orig400.png

Y NO SE ADIVINA: si no hay ningun tile con esa densidad, se dice que no lo hay.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

VRAM = Path(r"K:\Documents\Proyecto predeterminado\romtools\m7vram\vram.bin")

# La densidad del tramado, MEDIDA con romtools/tramado_densidad.py
DENSIDAD = 0.0743


def decodificar(datos: bytes, base: int, bpp: int) -> list:
    """Un tile de 8x8 en una lista de 8 filas de 8 indices de color.

    EL TAMANO, QUE ES LO QUE ME HIA FALLAR ANTES
    ==============================================
    Un tile de 8x8 con bpp bits por pixel ocupa 8 * bpp / 8 = bpp BYTES POR
    FILA, y bpp bytes en total:

        2 bits    2 bytes por fila, 16 bytes el tile
        4 bits    4 bytes por fila, 32 bytes el tile
        8 bits    8 bytes por fila, 64 bytes el tile

    Los planos van intercalados por MITAD de fila: en 4 bits, los bytes 4f y
    4f+1 son el plano 0 (la mitad izquierda y la derecha) y los 4f+2 y 4f+3 el
    plano 1. Por eso el desplazamiento del plano es 4f + 2*plano + x/8.
    """
    filas = []
    por_fila = bpp
    planos = bpp // 2
    mitad = bpp // 8          # bytes por cada mitad de fila en cada plano
    for f in range(8):
        fila = []
        for x in range(8):
            v = 0
            for pl in range(planos):
                i = base + f * por_fila + 2 * mitad * pl + (x // 8)
                v |= ((datos[i] >> (7 - (x % 8))) & 1) << pl
            fila.append(v)
        filas.append(fila)
    return filas


def dibujar(filas: list) -> str:
    return "\n".join("      " + "".join("#" if v else "." for v in f)
                     for f in filas)


def main() -> None:
    d = VRAM.read_bytes()
    print("=" * 74)
    print("  LOS TILES DE LA VRAM Y CUAL PUEDE SER EL TRAMADO")
    print("=" * 74)
    print("")
    print(f"  {VRAM}   {len(d)} bytes")
    print(f"  la densidad del tramado medida es del {DENSIDAD*100:.2f}%")
    print("")

    for bpp in (8, 4, 2):
        tam = 32 if bpp == 8 else (16 if bpp == 4 else 8)
        n = len(d) // tam
        print(f"  --- {bpp} bits por pixel, {tam} bytes por tile, "
              f"{n} tiles ---")
        print("")
        print("      indice  pixeles de color 1 sobre 64   que es")
        print("")
        candidatos = []
        for t in range(n):
            base = t * tam
            filas = decodificar(d, base, bpp)
            np = sum(1 for f in filas for v in f if v)
            dens = np / 64.0
            if abs(dens - DENSIDAD) < 0.045 and 0 < np < 64:
                candidatos.append((t, np, dens, filas))
        print(f"      hay {len(candidatos)} tiles con densidad parecida "
              f"al tramado:")
        print("")
        for t, np, dens, filas in candidatos:
            print(f"      tile {t:3d}   {np:2d}/64 = {dens*100:5.2f}%")
            print(dibujar(filas))
            print("")

        # y el histograma de densidades, para ver si hay algo raro
        hist = Counter()
        for t in range(n):
            base = t * tam
            filas = decodificar(d, base, bpp)
            np = sum(1 for f in filas for v in f if v)
            hist[np] += 1
        print("      el histograma de pixeles de color 1 por tile:")
        print("")
        for np in sorted(hist):
            marca = "  <-- cerca del 7,4%" if abs(np / 64.0 - DENSIDAD) < 0.045 else ""
            print(f"        {np:2d}/64   {hist[np]:4d} tiles{marca}")
        print()

    print("  LOS 4 TILES PRIMEROS, EN 4 BITS, PARA VERLOS")
    print("=" * 74)
    print()
    for t in range(4):
        print(f"  tile {t}:")
        print(dibujar(decodificar(d, t * 16, 4)))
        print()


if __name__ == "__main__":
    main()