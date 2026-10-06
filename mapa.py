"""
mapa.py - ENCONTRAR EL MAPA DE TILES Y LOS GRAFICOS EN LA VRAM REAL.

POR QUE HACE FALTA
==================
Hay una CONTRADICCION en la distribucion de la VRAM que no se puede resolver
suponiendo nada:

    Si el mapa de MODO 7 estuviera en [\$0000-\$03FF], y largeMap=false (32x32
    tiles = 1024 bytes), entonces los TILES 0-127 tambien estarian en [\$0000],
    porque un tile son 16 bytes y 128 tiles son 2048 bytes que empiezan en 0.

    O sea que el mapa y los tiles se solaparian. Uno de los dos supuestos es
    falso.

Y eso importa porque TODA la lectura del mapa depende de cual sea. Antes se leyo
un "mapa" en [\$0000] que tenia 1024 entradas con 133 indices distintos y tile 255
repetido 201 veces. Si [\$0000] son en realidad los TILES, ese mapa no existe y
todo lo sacado de ahi es inventado.

EL DATO NUEVO
============
Los 84 bytes de 0x55 estan TODOS en [\$0000-\$0FFF]. Ni uno en [\$1000-\$1FFF], que
es donde se ha supuesto que estan los tiles. Y en [\$1000-\$1000+32] hay:

    E7 18 E6 19 F4 0B F0 0F F8 0F E0 1F C0 3F 80 7F 00 08 00 08 00 08

Eso NO es un mapa de tiles: un mapa seria indice + paleta, y aqui hay bytes que
no encajan. Es un plano de bits con su paleta: E7 18 E6 19 son el plano y la
paleta de un tile. O sea que [\$1000] SI son graficos.

Y eso deja la contradiccion resuelta por el otro lado: si [\$1000] son los tiles
y [\$0000] es tambien tiles, entonces el MAPA esta en otro sitio, y hay que
encontrarlo.

COMO SE BUSCA
=============
Un mapa de tiles tiene una forma muy reconocible:

  - indice de 0 a 1023 en los bits 0-9
  - paleta de 0 a 7 en los bits 10-12
  - el byte alto por encima de 0x7F es RARO (seria prioridad, espejo o aumento)
  - y sobre todo: MUCHAS entradas REPETIDAS seguidas, porque un suelo es un
    color plano, no un dibujo

Se recorre la VRAM entera en pasos alineados y se puntua cada zona por cuantas
entradas validas tiene y cuantas son contiguas iguales. Un mapa de verdad saca
mucho mas que el ruido.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

VRAM = Path(__file__).parent / "m7vram" / "vram.bin"


def entrada(d: bytes, off: int) -> tuple:
    lo = d[off]
    hi = d[off + 1]
    return lo | ((hi & 0x03) << 8), (hi >> 2) & 0x07, hi


def puntuar(d: bytes, base: int, n: int) -> tuple:
    """Que de mapero tiene una zona de n entradas desde 'base'."""
    validas = 0
    tiles = []
    for i in range(n):
        t, pal, hi = entrada(d, base + i * 2)
        if t < 1024 and pal <= 7 and (hi & 0xF8) == 0:
            validas += 1
            tiles.append(t)
    if not validas:
        return 0.0, 0.0, 0
    c = Counter(tiles)
    # la entrada mas repetida, y cuantas hay iguales seguidas
    top = c.most_common(1)[0][1]
    rachas = 1
    mejor = 1
    for i in range(1, len(tiles)):
        if tiles[i] == tiles[i - 1]:
            rachas += 1
            mejor = max(mejor, rachas)
        else:
            rachas = 1
    return (validas / n), (top / n), mejor


def main() -> None:
    d = VRAM.read_bytes()
    print("=" * 74)
    print("  DONDE ESTA EL MAPA DE TILES, Y DONDE LOS GRAFICOS")
    print("=" * 74)
    print("")
    print(f"  {VRAM}")
    print("")

    print("  LA CONTRADICCION")
    print("")
    print("    Si el mapa de MODO 7 (1024 bytes) estuviera en [\$0000], y")
    print("    largeMap=false (32x32 tiles), los tiles 0-128 tambien empezarían")
    print("    en [\$0000] y se solaparian. Uno de los dos supuestos es falso.")
    print("")

    print("  LOS 84 BYTES DE 0x55, EN QUE ZONA ESTAN")
    print("")
    for nombre, a, b in (("[\$0000-\$0FFF]", 0, 0x1000),
                         ("[\$1000-\$1FFF]", 0x1000, 0x2000)):
        n = sum(1 for i in range(a, b) if d[i] == 0x55)
        print(f"     {nombre}   {n:4d}")
    print("")
    print("    Ni uno en [\$1000-\$1FFF], que es donde se suponía que estaban")
    print("    los tiles.")
    print("")

    print("  BUSCANDO EL MAPA, POR TODA LA VRAM")
    print("")
    print("     base    validas   la mas repetida   racha maxima")
    print("     (1024 entradas)")
    resultados = []
    for base in range(0, 0x1800, 0x100):
        v, t, r = puntuar(d, base, 1024)
        resultados.append((r, v, t, base))
        marca = ""
        if r >= 8:
            marca = "  <== parece un mapa"
        print(f"     [{base:04X}]   {100 * v:5.1f}%    {100 * t:5.1f}%        "
              f"{r:4d}{marca}")
    print("")
    resultados.sort(reverse=True)
    mejor = resultados[0]
    print(f"  LA ZONA MAS PARECIDA A UN MAPA: [{mejor[3]:04X}]")
    print(f"     {100 * mejor[1]:.1f}% de entradas validas")
    print(f"     la entrada mas repetida es el {100 * mejor[2]:.1f}% del mapa")
    print(f"     racha maxima de iguales seguidas: {mejor[0]}")
    print("")

    print("  ¿QUE HAY EN ESA ZONA?")
    print("")
    base = mejor[3]
    c = Counter()
    for i in range(1024):
        t, pal, hi = entrada(d, base + i * 2)
        c[t] += 1
    print("     los ocho tiles que mas se repiten:")
    for t, n in c.most_common(8):
        pal = entrada(d, base)[1]
        print(f"       tile {t:4d}   {n:5d} veces  ({100 * n / 1024:5.1f}%)")
    print("")

    print("  EL MAPO, COMO UNA IMAGEN DE 32x32")
    print("")
    sym = {}
    orden = []
    for i in range(1024):
        t, _, _ = entrada(d, base + i * 2)
        orden.append(t)
        if t not in sym:
            sym[t] = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"[len(sym) % 62]
    for y in range(32):
        print("     " + "".join(sym[orden[y * 32 + x]] for x in range(32)))
    print()
    print("     leyenda:")
    for t, s in list(sym.items())[:14]:
        print(f"       {s} = tile {t:4d}  ({c[t]} veces)")

    print("")
    print("  Y LOS GRAFICOS, SI ESTUVIERAN EN \$1000")
    print("")
    print("     Los primeros bytes de [\$1000] son:")
    seg = d[0x1000:0x1040]
    for f in range(0, 64, 16):
        print(f"       [{0x1000 + f:04X}]  " + " ".join(f"{b:02X}" for b in seg[f:f + 16]))
    print()
    print("     E7 18 E6 19 F4 0B F0 0F  son 4 filas de 2 bytes: eso es el PLANO")
    print("     DE BITS de un tile, con su paleta al lado. Si fuera un mapa,")
    print("     serian indices con paletas, y no lo son.")


if __name__ == "__main__":
    main()