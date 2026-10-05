"""
vram.py - ANALIZAR LA VRAM VOLCADA DEL FRAME 400.

QUE SE HA LOGRADO
=================
Por fin hay un puente con el emulador. La causa de que no lo hubiera era una
casilla en el dialogo Script -> Settings -> Script Window -> Restrictions
llamada "Allow access to I/O and OS functions", que esta DESMARCADA por defecto y
que ponerla en settings.json no activa. Y el otro ajuste que miente es "When a
script window is opened: Display the tutorial script", que hacia que se cargara
siempre Example.lua en vez de la sonda.

Con eso se ha volcado la VRAM entera (8 KB) del frame 400, que es el de
referencia.

LA ESTRUCTURA DE LA VRAM QUE IMPORTA
===================================
Con ppu.mode7.largeMap = false, el mapa de MODO 7 es de 32x32 tiles = 256x256
pixeles, y en la VRAM:

    $0000-$03FF   mapa de la capa 0 (BG1), 1 KB, 32x32 tiles de 8x8
    $0400-$07FF   la segunda pantalla de la capa 0
    $0800-$0BFF   mapa de la capa 1 (BG2)
    ...
    $1000-$1FFF   los TILES en si (el patron de graficos)

Un mapa de 32x32 tiles son 1024 entradas de 2 bytes. En SNES una entrada es:

    bits 0-9    indice del tile (0..1023)
    bits 10-12  paleta (0..7)
    bits 13-14  prioridad y espejo
    bit  15     aumento de X

O sea que un byte alto con bits 10-12 es 0x00-0x70 (no >0x7F si la prioridad y
el aumento de X estan a 0).

LO QUE SE BUSCA
===============
El suelo de la pista. Si el mapa de la capa 0 es un plano con el cesped, tiene
que tener MUCHOS indices de tile iguales, y ademas debe haber uno o dos tiles
repetidos que sean el tramado.

Y para leer un tile hay que saber cuantos bits por pixel usa la capa, que se
saca del registro BGMODE: el bit 2 del nibble alto es el "tile size" y el nibble
de los bits por pixel va en $212C.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

VRAM = Path(r"K:\Documents\Mesen2\LuaScriptData\Example\vram.bin")
PPU = Path(r"K:\Documents\Mesen2\LuaScriptData\Example\ppu.txt")


def entradas_mapa(b: bytes, base: int, n: int):
    """Las entradas de un mapa de tiles."""
    out = []
    for i in range(n):
        lo = b[base + i * 2]
        hi = b[base + i * 2 + 1]
        out.append({
            "tile": lo | ((hi & 0x03) << 8),
            "pal": (hi >> 2) & 0x07,
            "prio": (hi >> 3) & 1,
            "xflip": (hi >> 4) & 1,
            "yflip": (hi >> 5) & 1,
            "hi": hi,
        })
    return out


def main() -> None:
    b = VRAM.read_bytes()
    print("=" * 74)
    print("  LA VRAM DEL FRAME 400")
    print("=" * 74)
    print("")
    print(f"  {len(b)} bytes")
    print("")

    print("  CUANTO HAY EN CADA KB (un mapa de 32x32 son 1024 bytes):")
    for i in range(0, 8192, 1024):
        k = b[i:i + 1024]
        nz = sum(1 for x in k if x)
        print(f"    ${i:04X}-${i + 1023:04X}   {nz:5d} no nulos de 1024  "
              f"({100.0 * nz / 1024:3.0f}%)")
    print("")

    for nombre, base in (("capa 0 (BG1)", 0x0000),
                         ("capa 1 (BG2)", 0x0800)):
        ent = entradas_mapa(b, base, 1024)
        tiles = Counter(e["tile"] for e in ent)
        pals = Counter(e["pal"] for e in ent)
        print(f"  MAPA DE LA {nombre.upper()}")
        print("")
        print(f"    entradas: 1024   distintas: {len(tiles)}")
        print(f"    paletas usadas: {dict(sorted(pals.items()))}")
        print("")
        print("    los ocho tiles que mas se repiten:")
        for t, n in tiles.most_common(8):
            print(f"       tile {t:4d}  ({t * 16:5d} en VRAM)  {n:5d} veces "
                  f"({100.0 * n / 1024:5.1f}% del mapa)")
        print("")

    print("=" * 74)
    print("  LOS TILES, LEIDOS EN EL MAPA DE LA CAPA 0")
    print("=" * 74)
    print("")
    print("  Para leer un tile hay que saber los bits por pixel de la capa, que")
    print("  no vienen en ppu.txt. Se muestran los bytes en crudo y se deduce")
    print("  mirando si son un patron coherente.")
    print("")
    ent0 = entradas_mapa(b, 0x0000, 1024)
    usados = [t for t, _ in Counter(e["tile"] for e in ent0).most_common(4)]
    for t in usados:
        off = t * 16
        datos = b[off:off + 16]
        print(f"    tile {t:4d}  (VRAM ${off:04X})   {datos.hex(' ')}")
        print(f"                         como bytes de patron: "
              f"{' '.join(f'{x:02X}' for x in datos)}")
    print("")
    print("  Y en 4 bits por pixel, que son 32 bytes por tile y estos son 16:")
    print("  o el mapa no es de 4 bpp, o el tile esta partido en dos mitades.")
    print("")

    print("=" * 74)
    print("  EL MAPA DE LA CAPA 0, COMO UNA IMAGEN DE 32x32 TILES")
    print("=" * 74)
    print("")
    print("    cada letra es un indice de tile distinto, para ver la forma:")
    simbolos = {}
    orden = [e["tile"] for e in ent0]
    for t in orden:
        if t not in simbolos:
            simbolos[t] = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnop"[len(simbolos) % 62]
    for y in range(32):
        fila = "".join(simbolos[ent0[y * 32 + x]["tile"]] for x in range(32))
        print(f"    {y:2d}  {fila}")
    print("")
    print("    leyenda:")
    for t, s in list(simbolos.items())[:20]:
        n = sum(1 for e in ent0 if e["tile"] == t)
        pal = next(e["pal"] for e in ent0 if e["tile"] == t)
        print(f"      {s} = tile {t:4d}, paleta {pal}, {n:4d} veces")


if __name__ == "__main__":
    main()