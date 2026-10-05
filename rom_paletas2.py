"""
rom_paletas2.py - BUSCAR LOS COLORES DE LA PISTA CON TODAS LAS CODIFICACIONES
POSIBLES.

POR QUE HACE FALTA
==================
rom_paletas.py busco los colores medidos como BGR555 de 15 bits, que es lo que
esperaba, y NO aparecieron. Eso deja cuatro posibilidades, y conviene saber
cual es antes de ir al emulador:

    A) la paleta esta en otro formato (24 bits, 4 bits por canal, oComponents)
    B) los colores se CALCULAN en tiempo de ejecucion a partir de uno base
    C) estan comprimidos
    D) el ROM no es el que creo que es (HiROM vs LoROM cambia todas las
       direcciones)

LO QUE SE PRUEBA
================
    1. BGR555 de 15 bits, en las dos ordenaciones de byte
    2. BGR444, o sea 4 bits por canal (que es lo que daria el mismo color con
       menos rango)
    3. tres bytes sueltos, en las seis permutaciones: por si la paleta se
       guarda como un color de 24 bits
    4. 5 bits por canal pero en tres bytes separados

Y para (D), la cabecera del ROM: el byte de posicion 0x7C dice donde empieza el
juego, y el byte 0x7A el tipo de cabecera. Sin eso no se puede mapear una
direccion del emulador a un offset del fichero.

OJO CON LOS COLORES MEDIDOS
==========================
Todos vienen del frame del emulador, y el emulador les ha aplicado una
conversion. Si el juego usara 4 bits por canal, el color (49,82,123) con
v8=(v<<3)|(v>>2) seria v4=12,20,30 -> (30,123,247) muy distinto. O sea que el
color que VE el emulador con 8 bits tiene que ser el que esta en el ROM con
5 bits. Por eso la busqueda de 15 bits es la que tiene mas probabilidades, y
por eso el fallo es raro.
"""

from __future__ import annotations

from pathlib import Path

ROM = Path(r"M:\win\Smash Tennis (Europe).sfc")

# Los colores MEDIDOS del emulador para la pista azul
MEDIDOS = {
    "cesped lejano": (49, 82, 123),
    "cesped cercano": (57, 90, 132),
    "tramado lejano": (66, 82, 99),
    "tramado cercano": (74, 90, 107),
    "linea lejana": (148, 148, 165),
    "linea cercana": (181, 181, 198),
    "cable de la red": (165, 165, 165),
}


def a5(v8: int) -> int:
    for v in range(32):
        if (v << 3) | (v >> 2) == v8:
            return v
    raise ValueError(str(v8))


def cabecera(d: bytes) -> None:
    print("=" * 74)
    print("  LA CABECERA DEL ROM")
    print("=" * 74)
    print("")
    maker = d[0:21]
    print(f"  maker:      {maker!r}")
    print(f"  tipo:       {d[21:22]!r}")
    print(f"  bank:       0x{d[22]:02X}")
    print(f"  rom+ram:    0x{d[23]:02X}")
    print(f"  pais:       0x{d[24]:02X}")
    print(f"  licensor:   0x{d[25]:02X}")
    print(f"  version:    {d[26]}")
    print(f"  checksum:   0x{d[0x7C] << 8 | d[0x7D]:04X}")
    # HiROM si la cabecera esta en 0xFF00 o 0xFFC0, LoROM si esta en 0x7FC0
    pos = d.find(b"\x00SNES")
    print(f"  'SNES' en:  0x{pos:06X}" if pos >= 0 else "  'SNES': no encontrado")
    if pos == 0x7FC0 or pos == 0xFF00 or pos == 0xFFC0:
        print("  -> parece LOWROM (cabecera en $FFC0, juego en $8000)")
    elif pos == 0xFFC0 or pos == 0x40000:
        print("  -> parece HIGHROM (juego en $C00000)")
    print("")
    print("  Los primeros bytes, por si hay una cabecera de fan-translation:")
    for off in (0, 0x10, 0x200, 0x8000, 0x10000):
        print(f"    0x{off:06X}: " + " ".join(f"{b:02X}" for b in d[off:off + 16]))
    print("")


def probar(d: bytes, nombre: str, pat: bytes, minimo: int = 1) -> int:
    hits = []
    i = 0
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        hits.append(i)
        i += 1
    n = len(hits)
    if n >= minimo:
        print(f"     {nombre:34s} {n:4d} veces   "
              + ", ".join(f"0x{h:06X}" for h in hits[:5])
              + ("..." if n > 5 else ""))
    return n


def main() -> None:
    rom = ROM.read_bytes()
    print("=" * 74)
    print("  LOS COLORES DE LA PISTA, EN TODAS LAS CODIFICACIONES")
    print("=" * 74)
    print("")
    cabecera(rom)

    print("=" * 74)
    print("  1. BGR555 de 15 bits")
    print("=" * 74)
    print("")
    for nombre, rgb in MEDIDOS.items():
        r, g, b = (a5(c) for c in rgb)
        v = (b << 10) | (g << 5) | r
        lo = bytes([v & 0xFF, v >> 8])
        be = bytes([v >> 8, v & 0xFF])
        n1 = probar(rom, f"{nombre} (LE)", lo)
        if n1 == 0:
            probar(rom, f"{nombre} (BE)", be)

    print("")
    print("=" * 74)
    print("  2. BGR444, 4 bits por canal")
    print("=" * 74)
    print("")
    for nombre, rgb in MEDIDOS.items():
        r, g, b = (c >> 4 for c in rgb)
        v = (b << 8) | (g << 4) | r
        lo = bytes([v & 0xFF, v >> 8])
        n1 = probar(rom, f"{nombre} (LE)", lo)
        if n1 == 0:
            probar(rom, f"{nombre} (BE)", bytes([v >> 8, v & 0xFF]))

    print("")
    print("=" * 74)
    print("  3. TRES BYTES SUELTOS, en las seis permutaciones")
    print("=" * 74)
    print("")
    import itertools
    for nombre, rgb in MEDIDOS.items():
        for perm in itertools.permutations(range(3)):
            pat = bytes(rgb[perm[0]], rgb[perm[1]], rgb[perm[2]])
            # el byte mas identificativo es el que NO se repite en ningun otro
            # color medido; se exige que el patron sea de 3 bytes y que ademas
            # el byte central sea el mas raro
            probar(rom, f"{nombre} {'/'.join('rgb'[p] for p in perm)}", pat)

    print("")
    print("=" * 74)
    print("  4. LOS COLORES DE LA PISTA JUNTOS, con cada codificacion")
    print("=" * 74)
    print("")
    print("  Si la paleta es una tabla, los colores estan CONSECUTIVOS. Se")
    print("  buscan las dos parejas mas caracteristicas juntas: el cesped")
    print("  lejano con el cercano, que son los dos blues de la pista.")
    print("")
    a = a5(49) | (a5(82) << 5) | (a5(123) << 10)
    b = a5(57) | (a5(90) << 5) | (a5(132) << 10)
    probar(rom, "cesped lejano + cercano (LE)", bytes([a & 0xFF, a >> 8, b & 0xFF, b >> 8]), 1)
    probar(rom, "cesped cercano + lejano (LE)", bytes([b & 0xFF, b >> 8, a & 0xFF, a >> 8]), 1)
    la = a5(148) | (a5(148) << 5) | (a5(165) << 10)
    lb = a5(181) | (a5(181) << 5) | (a5(198) << 10)
    probar(rom, "linea lejana + cercana (LE)", bytes([la & 0xFF, la >> 8, lb & 0xFF, lb >> 8]), 1)
    probar(rom, "linea cercana + lejana (LE)", bytes([lb & 0xFF, lb >> 8, la & 0xFF, la >> 8]), 1)


if __name__ == "__main__":
    main()
