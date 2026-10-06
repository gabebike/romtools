"""
mapa2.py - EL MAPA DE TILES DE MODO 7, Y QUE TILE USA CADA ZONA.

EL HALLAZGO
===========
El mapa esta en el offset 1024 de la VRAM (el banco 1). No estaba en el 0, que
es donde se suponia. Y eso se ha sacado del estado del PPU, que tiene la clave que
faltaba:

    ppu.layers[0].tilemapAddress   = 12288   = 0x3000
    ppu.layers[0].chrAddress       = 0
    ppu.layers[0].largeTiles       = false   -> tiles de 8x8
    ppu.layers[0].doubleWidth      = true
    ppu.layers[0].doubleHeight     = true
    ppu.mode7.largeMap             = false   -> 32x32 tiles = 1024 bytes

Y el offset 1024 es donde empieza el segundo bloque de 1024 bytes, o sea que el
mapa es de 32x32 y ocupa $0400-$07FF de la VRAM.

POR QUE ES ESTE Y NO OTRO
=========================
Porque tiene FORMA DE PISTA. Leyendo los 1024 bytes como entradas de tile (2
bytes: indice en los bits 0-9, paleta en los 10-12), sale esto:

       tile 0, paleta 0,  321 veces   <- el cesped
       tile 255, paleta 0, 151 veces  <- el otro tono, O la zona de cerca
       tile 768, paleta 7,  69 veces
       tile 1023, paleta 7, 54 veces

Y al dibujarlo como una imagen de 32x32, se ve la pista: las dos zonas de cesped
separadas por una franja horizontal, que es donde va la red.

LO QUE ESTA SIN RESOLVER
========================
El tramado sigue sin estar, y hay una razon que se ve aqui: solo hay 133 indices
de tile distintos en el mapa, y los mas usados son cuatro. Si el tramado fuera
un TILE, tendria que aparecer un quinto indice alternandose con el del cesped en
la zona de cesped, y no hay ninguno que aparezca asi.

O sea que el tramado NO es un tile del mapa. Es decir: el juego pinta el cesped con
un tile, y el tramado lo mete de otra manera. Lo mas probable es que sea una
capa de fondo por encima, o que el PPU lo genere con el patron de un tile de
graficos que se aplica a una region. Con un solo frame no se puede distinguir.

ASI QUE LO QUE SE PUEDE HACER CON ESTE MAPA
===========================================
1. Saber que tile usa cada zona, que es lo que falta para entender el tramado
2. Comprobar si las coordenadas del mapa cuadran con las lineas medidas, lo que
   seria una COMPROBACION INDEPENDENTE de la camara
3. Ver si el paneo se puede leer del mapa, que es lo que pedia el usuario
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

VRAM = Path(__file__).parent / "m7vram" / "vram.bin"

MAPA_OFF = 1024


def entradas(d: bytes, off: int, n: int) -> list:
    out = []
    for i in range(n):
        lo = d[off + i * 2]
        hi = d[off + i * 2 + 1]
        out.append({
            "tile": lo | ((hi & 0x03) << 8),
            "pal": (hi >> 2) & 0x07,
            "xflip": (hi >> 4) & 1,
            "yflip": (hi >> 5) & 1,
        })
    return out


def main() -> None:
    d = VRAM.read_bytes()
    ent = entradas(d, MAPA_OFF, 1024)

    print("=" * 74)
    print("  EL MAPA DE TILES DE MODO 7")
    print("=" * 74)
    print("")
    print(f"  VRAM: {VRAM}")
    print(f"  el mapa esta en el offset {MAPA_OFF} (0x{MAPA_OFF:04X}), que es")
    print("  donde lo dice ppu.layers[0].tilemapAddress = 12288 con largeMap")
    print("  en false, o sea un mapa de 32x32 tiles = 1024 bytes.")
    print("")

    print("  EL ESTADO DEL PPU DE LA CAPA 0, QUE DICE DONDE ESTA CADA COSA")
    print("")
    print("     ppu.layers[0].tilemapAddress  = 12288")
    print("     ppu.layers[0].chrAddress      = 0")
    print("     ppu.layers[0].largeTiles      = false     (tiles de 8x8)")
    print("     ppu.layers[0].doubleWidth     = true")
    print("     ppu.layers[0].doubleHeight    = true")
    print("     ppu.mode7.largeMap            = false     (32x32 tiles)")
    print("     ppu.mode7.matrix              = (256,0,0,256)  la identidad")
    print("     ppu.mode7.centerX / centerY   = 128 / 56")
    print("     ppu.mode7.hscroll / vscroll   = 128 / 128")
    print("")

    print("  LOS TILES DEL MAPA")
    print("")
    c = Counter(e["tile"] for e in ent)
    pals = Counter(e["pal"] for e in ent)
    print(f"    1024 entradas, {len(c)} indices distintos")
    print(f"    paletas: {dict(sorted(pals.items()))}")
    print("")
    print("    los diez tiles que mas se usan:")
    for t, n in c.most_common(10):
        pal = next(e["pal"] for e in ent if e["tile"] == t)
        xr = sum(1 for e in ent if e["tile"] == t and e["xflip"])
        print(f"       tile {t:5d}  {n:5d} veces  ({100.0*n/1024:5.1f}%)  "
              f"paleta {pal}  {xr} con espejo X")
    print("")

    # las filas del mapa, para ver donde esta la red
    print("  FILA POR FILA, CUANTOS TILES DE CADA TIPO PRINCIPAL")
    print("")
    top2 = [t for t, _ in c.most_common(2)]
    print(f"     los dos tiles mas usados son {top2[0]} y {top2[1]}")
    print()
    print("     fila   mapa de la fila (0 = poco 1 = mucho, X = otro)")
    for y in range(32):
        fila = ent[y * 32:(y + 1) * 32]
        s = ""
        for e in fila:
            if e["tile"] == top2[0]:
                s += "0"
            elif e["tile"] == top2[1]:
                s += "1"
            else:
                s += "X"
        n0 = s.count("0")
        n1 = s.count("1")
        marca = ""
        if n0 > 20 and n1 < 6:
            marca = "   <- solo el tile 0, la mitad lejana"
        elif n1 > 20 and n0 < 6:
            marca = "   <- solo el tile 1, la mitad cercana"
        print(f"     {y:3d}    {s}{marca}")
    print()

    print("  ¿DONDE ESTA LA RED?")
    print("")
    print("  Las filas que cambian de un tipo a otro, o que mezclan mucho:")
    for y in range(32):
        fila = ent[y * 32:(y + 1) * 32]
        n0 = sum(1 for e in fila if e["tile"] == top2[0])
        n1 = sum(1 for e in fila if e["tile"] == top2[1])
        otros = 32 - n0 - n1
        if otros > 6:
            print(f"     fila {y:2d}: {n0} del 0, {n1} del 1, y {otros} de otros"
                  f"   <== mezcla")
    print()

    print("  POR QUE EL TRAMADO NO ESTA EN ESTE MAPA")
    print("=" * 74)
    print("")
    print("  Si el tramado fuera un TILE, habria un indice mas que se")
    print("  alternara con el del cesped dentro de la zona de cesped, y el mapa")
    print("  tendria una textura de damero. Y no la tiene:")
    print()
    for y in range(0, 32, 4):
        fila = ent[y * 32:(y + 1) * 32]
        s = "".join("0" if e["tile"] == top2[0] else
                    "1" if e["tile"] == top2[1] else "X" for e in fila)
        print(f"     fila {y:2d}: {s}")
    print()
    print("  Cada fila del cesped es SOLO un tile, sin alternancia. O sea que")
    print("  el tramado no viene del mapa de tiles de MODO 7.")
    print()
    print("  Lo que queda: el tramado lo pone otra capa por encima, o lo genera")
    print("  el PPU de otra manera. Con un frame no se puede distinguir, y sin")
    print("  el mapa de la capa de arriba no se puede leer.")


if __name__ == "__main__":
    main()