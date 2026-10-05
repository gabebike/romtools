"""
rom_paletas.py - LOCALIZAR LAS PALETAS DE LAS PISTAS DENTRO DEL ROM.

POR QUE NO HAY QUE IR AL EMULADOR PARA ESTO
===========================================
Conducir el emulador por la GUI es lento y frágil. Pero los colores de la pista
estan MEDIDOS en el emulador, y de ahi se deduce la codificacion, que es lo que
permite buscarlos en el propio ROM:

    el PPU de SNES guarda los colores en BGR555: 5 bits por canal
    Mesen2 (y el resto de emuladores) amplía de 5 a 8 bits con

        v8 = (v5 << 3) | (v5 >> 2)

    Comprobado con un color medido:
        rojo 49  ->  v5 = 6   ->  (6<<3)|(6>>2) = 48|1 = 49   SI
        verde 82 ->  v5 = 10  ->  (10<<3)|(10>>2) = 80|2 = 82  SI
        azul 123 ->  v5 = 15  ->  (15<<3)|(15>>2) = 120|3 = 123 SI

O sea que la conversion es exactamente esa, y los valores de 5 bits de cada
color medido son:

    ( 49, 82,123) -> ( 6, 10, 15) -> 0x3D46
    ( 57, 90,132) -> ( 7, 11, 16) -> 0x4167
    ( 66, 82, 99) -> ( 8, 10, 12) -> 0x3148     el tramado lejano
    ( 74, 90,107) -> ( 9, 11, 13) -> 0x3569     el tramado cercano
    (148,148,165) -> (18, 18, 20) -> 0x5252     linea lejana
    (181,181,198) -> (22, 22, 24) -> 0x62D6     linea cercana

Con esos numeros se busca la secuencia en el ROM. Si aparece, ESA es la paleta de
la pista azul, y todo lo que este al lado (los otros colores, y las tablas de
los otros campos) sale tambien.

LO QUE NO HACE
==============
No localiza los TILES ni el MAPA DE TILES, que es otra cosa: eso son bytes de
patrones de pixels y no tienen forma reconocible. Para eso hace falta saber
donde se escriben en VRAM, que es lo que se mide con el emulador. Aqui solo se
buscan las PALETAS, que si tienen forma.
"""

from __future__ import annotations

from pathlib import Path

ROM = Path(r"M:\win\Smash Tennis (Europe).sfc")

# Los colores medidos en la pista azul (night / backdrop noche), y su valor de
# 15 bits segun v8 = (v5 << 3) | (v5 >> 2)
MEDIDOS = {
    "cesped lejano  ( 49, 82,123)": (0x3D46, (49, 82, 123)),
    "cesped cercano ( 57, 90,132)": (0x4167, (57, 90, 132)),
    "tramado lejano ( 66, 82, 99)": (0x3148, (66, 82, 99)),
    "tramado cerca  ( 74, 90,107)": (0x3569, (74, 90, 107)),
    "linea lejana   (148,148,165)": (0x5252, (148, 148, 165)),
    "linea cercana  (181,181,198)": (0x62D6, (181, 181, 198)),
    "red cable      (165,165,165)": (0x5295, (165, 165, 165)),
    "rojo arena     (173,140,115)": (0x4CAB, (173, 140, 115)),
}


def a5(v8: int) -> int:
    """El valor de 5 bits que devuelve v8 al ampliarse."""
    for v in range(32):
        if (v << 3) | (v >> 2) == v8:
            return v
    raise ValueError(f"{v8} no sale de ningun valor de 5 bits")


def bgr555(rgb) -> int:
    r, g, b = (a5(c) for c in rgb)
    return (b << 10) | (g << 5) | r


def buscar(datos: bytes, pat: bytes):
    """Todas las posiciones de un patron de 2 bytes, alineadas a palabra."""
    out = []
    i = 0
    while True:
        i = datos.find(pat, i)
        if i < 0:
            return out
        if i % 2 == 0:
            out.append(i)
        i += 1


def main() -> None:
    rom = ROM.read_bytes()
    print("=" * 74)
    print("  BUSCANDO LAS PALETAS DE LA PISTA EN EL ROM")
    print("=" * 74)
    print("")
    print(f"  ROM: {ROM}   {len(rom)} bytes")
    print("")
    print("  La conversion de 5 a 8 bits del emulador, comprobada:")
    for v in range(0, 32, 5):
        print(f"     5 bits {v:2d} -> 8 bits {(v << 3) | (v >> 2):3d}")
    print("")
    print("  COLORES MEDIDOS, Y SU BUSQUEDA EN EL ROM")
    print("")
    print("     color                     5 bits      15 bits   en el ROM")

    for nombre, (rgb) in ((k, v[1]) for k, v in MEDIDOS.items()):
        val = bgr555(rgb)
        pat = bytes([val & 0xFF, (val >> 8) & 0xFF])
        hits = buscar(rom, pat)
        marca = (", ".join(f"0x{h:06X}" for h in hits[:8])
                 + (f"  (+{len(hits) - 8} mas)" if len(hits) > 8 else ""))
        print(f"     {nombre:26s} {val:04X}     {pat.hex():8s} {marca if hits else 'NO ENCONTRADO'}")

    print("")
    print("  BUSCANDO LA PALETA COMPLETA COMO UNA SECUENCIA")
    print("")
    print("  Si los seis colores de la pista estan JUNTOS en el ROM, es que la")
    print("  paleta esta guardada como una tabla. Se prueban los ordenes mas")
    print("  probables: por indice de pista, y agrupado por mitades.")
    print("")

    c = {k: bgr555(v[1]) for k, v in MEDIDOS.items()}
    pares = {
        "cesped lejano": c["cesped lejano  ( 49, 82,123)"],
        "cesped cerca": c["cesped cercano ( 57, 90,132)"],
        "tramado lejos": c["tramado lejano ( 66, 82, 99)"],
        "tramado cerca": c["tramado cerca  ( 74, 90,107)"],
        "linea lejos": c["linea lejana   (148,148,165)"],
        "linea cerca": c["linea cercana  (181,181,198)"],
    }
    sec = list(pares.items())
    for orden in (
        [2, 3, 0, 1, 4, 5],      # tramados, cespeds, lineas
        [0, 1, 2, 3, 4, 5],      # en orden
        [4, 5, 0, 1, 2, 3],      # lineas, cespeds, tramados
        [0, 1, 4, 5, 2, 3],      # cespeds, lineas, tramados
    ):
        pat = b""
        for i in orden:
            v = sec[i][1]
            pat += bytes([v & 0xFF, (v >> 8) & 0xFF])
        hits = buscar(rom, pat)
        nombres = " ".join(sec[i][0] for i in orden)
        if hits:
            print(f"     ENCONTRADO  {nombres}")
            for h in hits[:6]:
                print(f"        0x{h:06X}")
        else:
            print(f"     no         {nombres}")


if __name__ == "__main__":
    main()