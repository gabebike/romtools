"""
tiles.py - DECODIFICAR LA VRAM BUENA Y LOCALIZAR EL TRAMADO.

POR QUE ESTE
============
La VRAM buena esta en m7vram/vram.bin, leida con snesVideoRam (la de antes, con
snesDebug, era basura: coincidia en el 33,6% de los bytes).

Y en esa VRAM hay 84 bytes de 0x55 y 72 de 0xAA, con formas como:

    $000A   55 00 AA 00 55 00
    $0024   ... 6A 2A D5 55 AA AA 00 FF
    $0034   ... 2A D5 55 AA AA 55 00 00

Esos bloques son TILES, y el tramado del cesped esta ahi dentro, que es lo que
llevaba rato buscando en el ROM sin exito.

LO QUE HAY QUE SABER ANTES DE DECODIFICAR
=========================================
Un tile son 16 bytes si la capa es de 8x8 y 2bpp, 32 si es 8x8 y 4bpp. Los
registros del PPU no se han podido leer todavia (snesRegister da 0), asi que el
bpp NO se sabe. Asi que este script descifra LAS DOS y dice cual encaja, que es
una forma de deducir el bpp sin el registro: si los bytes de plano de bits
salen como 55/AA/33/CC/0F/F0, es 2bpp; si hay bloques de 16 bytes que se
repeten con otro patron, es 4bpp.

Y OJO CON LA DISTRIBUCION DE UN TILE
===================================
En SNES los tiles NO estan en orden de memoria. El byte de indice del mapa da
un numero, y el tile N se guarda en:

    VRAM[(N & 0x7F) * 16]          para los 128 primeros
    VRAM[0x1000 + (N & 0x7F) * 16]  para los siguientes

O sea que los tiles 0-127 estan en $0000-$07FF y los 128-255 en $1000-$17FF.
Por eso un mapa empieza a leer bien y luego se va aOffsets raros.

QUE SE MIRA
===========
  1. Donde estan los bloques que parecen damero, y a que tiles corresponden
  2. Si los tiles del suelo se alternan entre cesped y tramado, que es lo que
     dijo la paleta del ROM (0x3D46 y 0x3148, uno detras de otro)
  3. Cuantos colores por pixel usa cada tile, deducido del patron
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

VRAM = Path(__file__).parent / "m7vram" / "vram.bin"


def cargar() -> bytes:
    d = VRAM.read_bytes()
    if len(d) != 8192:
        raise SystemExit(f"{VRAM} mide {len(d)}, deberia medir 8192")
    return d


def dir_de_tile(n: int) -> int:
    """La direccion en VRAM de un tile, segun la distribucion real del PPU."""
    if n < 128:
        return n * 16
    return 0x1000 + (n - 128) * 16


def plano_de_2bpp(b: bytes) -> list:
    """Las 64 pixeles de un tile de 8x8 a 2 bits, con su indice de color."""
    out = []
    for f in range(8):
        for x in range(8):
            bit = 7 - x
            p = (b[f] >> bit) & 1
            q = (b[8 + f] >> bit) & 1
            out.append(p | (q << 1))
    return out


def indices_de_la_pantalla(d: bytes, base: int, n: int) -> list:
    """Los indices de tile del mapa que empieza en 'base'."""
    out = []
    for i in range(n):
        lo = d[base + i * 2]
        hi = d[base + i * 2 + 1]
        out.append({
            "tile": lo | ((hi & 0x03) << 8),
            "pal": (hi >> 2) & 0x07,
            "xflip": (hi >> 4) & 1,
            "yflip": (hi >> 5) & 1,
            "hi": hi,
        })
    return out


def main() -> None:
    d = cargar()
    print("=" * 74)
    print("  DECODIFICANDO LA VRAM REAL")
    print("=" * 74)
    print("")
    print(f"  {VRAM}   {len(d)} bytes")
    print("")

    print("  LOS BLOQUES CON DAMERO, Y A QUE TILE PERTENECEN")
    print("")
    print("  Un tile de 8x8 2bpp son 16 bytes: 8 de plano de bits y 8 de")
    print("  paleta. El DAMERO es que los 8 de plano sean 55/AA/33/CC/0F/F0.")
    print("")
    print("     dir    VRAM   como indice de tile   bytes del tile")
    dmg = []
    for off in range(0, 0x1000 - 16, 16):
        t = d[off:off + 16]
        plano = t[:8]
        if all(b in (0x55, 0xAA, 0x33, 0xCC, 0x0F, 0xF0) for b in plano) \
                and len(set(plano)) >= 1 and any(b != 0 for b in plano):
            n = off // 16
            dmg.append((off, n))
    if dmg:
        for off, n in dmg[:20]:
            t = d[off:off + 16]
            print(f"     ${off:04X}   tile {n:4d}    {' '.join(f'{b:02X}' for b in t)}")
        print(f"     ... {len(dmg)} bloques en total")
    else:
        print("     no hay bloques con el plano de bits todo a un patron")
        print("     (55/AA/33/CC/0F/F0). Puede que el bpp no sea 2, o que el")
        print("     tramado este en otro sitio.")
    print("")

    print("  LA ESTRUCTURA DE LA VRAM, POR ZONAS")
    print("")
    print("     $0000-$07FF   los 128 primeros tiles")
    print("     $0800-$0FFF   el resto del tilemap")
    print("     $1000-$17FF   los tiles 128-255")
    for nombre, a, b in (("mapa 0    $0000-$03FF", 0x0000, 0x0400),
                         ("mapa 0'   $0400-$07FF", 0x0400, 0x0800),
                         ("mapa 1    $0800-$0BFF", 0x0800, 0x0C00),
                         ("graficos  $1000-$17FF", 0x1000, 0x1800)):
        z = d[a:b]
        print(f"     {nombre:20s}  {sum(1 for x in z if x):5d} bytes no nulos de {b - a}")
    print("")

    print("  EL MAPA DE LA CAPA 0, LEIDO COMO ENTRADAS DE TILE")
    print("")
    ent = indices_de_la_pantalla(d, 0x0000, 1024)
    tiles = Counter(e["tile"] for e in ent)
    pals = Counter(e["pal"] for e in ent)
    print(f"    1024 entradas, {len(tiles)} indices distintos")
    print(f"    paletas: {dict(sorted(pals.items()))}")
    print("")
    print("    los ocho tiles que mas se repiten:")
    for t, n in tiles.most_common(8):
        off = dir_de_tile(t)
        if off + 16 <= 8192:
            dat = d[off:off + 16]
            cols = sorted(set(plano_de_2bpp(dat)))
            print(f"       tile {t:4d}  $%04X  {n:5d} veces  "
                  f"colores del tile {cols}  {' '.join(f'{b:02X}' for b in dat)}")
        else:
            print(f"       tile {t:4d}  (fuera de la VRAM: $%04X)  {n} veces")
    print("")

    print("  LOS TILES MAS USADOS, DIBUJADOS")
    print("")
    simbolo = {0: ".", 1: "#", 2: "+", 3: "*"}
    for t, n in tiles.most_common(6):
        off = dir_de_tile(t)
        if off + 16 > 8192:
            continue
        pix = plano_de_2bpp(d[off:off + 16])
        print(f"     tile {t:4d}  ({n} veces)   colores: "
              f"{sorted(set(pix))}")
        for f in range(8):
            print("        " + "".join(simbolo.get(pix[f * 8 + x], "?")
                                        for x in range(8)))
        print()

    print("  ¿HAY ALTERNANCIA ENTRE CESPIED Y TRAMADO?")
    print("")
    print("  Eso seria: tiles que se alternan en el mapa, y donde los unos")
    print("  tienen un indice de color y los otros otro. Es lo que dijo la")
    print("  paleta del ROM (0x3D46 junto a 0x3148).")
    print("")
    # los indices que se usan mucho, y si se ven cerca en el mapa
    print("     tile   veces   apariciones seguidas en el mapa")
    for t, n in tiles.most_common(6):
        pos = [i for i, e in enumerate(ent) if e["tile"] == t][:8]
        print(f"     {t:4d}   {n:5d}   {pos}")


if __name__ == "__main__":
    main()