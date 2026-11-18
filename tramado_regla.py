"""
tramado_regla.py - LA REGLA EXACTA DEL TRAMADO, O SU NEGATIVA.

LO QUE SE SABE AHORA
====================
Del volcado del ROM sale que el tramado NO es una textura sino el segundo color
de la paleta del cesped:

    0x0D0D33  ( 57, 90,132)   cesped cercano
    0x0D0D35  ( 74, 90,107)   tramado cercano
    0x0D0D53  ( 49, 82,123)   cesped lejano
    0x0D0D55  ( 66, 82, 99)   tramado lejano

y que los dos salen en el orden (A B A B), o sea que los TILES del suelo
alternan entre cesped y tramado.

ADEMAS el frame de referencia NO TIENE PANEO, y eso esta medido, no supuesto:
en m7probe/m7scroll.txt, el frame 400 tiene ppu.mode7.vscroll = 128, y la ley
medida es pan_y = 128 - vscroll, luego pan_y = 0. Ademas ppu.mode7.hscroll = 128
y el estudio de la camara Panoramica concluyo que el lateral no lo explica
(R2 = 0,34), asi que pan_x = 0.

ASI QUE LA REGLA SE PUEDE BUSCAR SIN BARRER NADA: con pan 0 la posicion en el
mundo de cada pixel sale directamente de la proyeccion calibrada.

LO QUE SE PRUEBA
================
El tramado es una funcion f(x, z) del mundo. Se prueban las reglas binarias mas
simples, y para cada una se mide cuantos de los 4.263 pixeles de tramado acierta
y cuantos de los CESSPED LIMPIOS marca por error (que es el coste de equivocarse).

Las reglas:
    x par              -> tramado si el pixel cae en x par
    z par
    (x+z) par          -> damero, que es lo que daria una alternancia de tiles
    (x-z) par
    fraccion de x      -> el tramado cae en fracciones concretas del ancho
    fraccion de z
    (x+z) par y z>0    -> solo en la mitad cercana
    franja de tiles    -> el tramado cae en un tile si y solo si, dentro del
                          tile, la posicion cumple algo

UNA REGLA QUE FUNCIONA TIENE QUE DAR CERCA DEL 100% EN LOS ACERTOS Y CERCA DEL
0% EN LOS FALSOS POSITIVOS. Una que de 20%/20% no sirve para nada y lo dira el
script.
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, r"R:\Documents\Proyecto predeterminado\smash-tennis-py")
from src.render.camera import Camera  # noqa: E402
from src.sim import court as C  # noqa: E402

ORIG = Path(r"R:\Documents\Proyecto predeterminado\romtools\orig400.png")

TRA = {(66, 82, 99), (74, 90, 107)}
CES = {(49, 82, 123), (57, 90, 132)}

# tamano del tile de Mode 7. En Mode 7 el mapa esta en tiles de 8x8 pixeles, y
# como la matriz es la IDENTIDAD (8.8 fijo = 1,0), 1 pixel de pantalla es 1
# pixel de mundo. Los tiles son de 8 pixeles de mundo.
TILE = 8.0


def main() -> None:
    im = Image.open(ORIG).convert("RGB")
    p = im.load()
    cam = Camera(256, 224)
    cam.set_pan(0.0, 0.0)          # MEDIDO, no supuesto

    # El ancho de la pista en metros, y la escala, para pasar de filas a metros.
    # Se recorre pixel a pixel y se guardan los pixeles de la pista con su (x,z)
    muestras = []
    for sy in range(224):
        z = cam.z_de_y(float(sy))
        if abs(z) > C.BASELINE_HALF:
            continue
        e = cam.escala_x(z)
        for sx in range(256):
            x = (float(sx) - cam.cx) / e
            if abs(x) > C.DOUBLES_HALF_W:
                continue
            c = p[sx, sy]
            if c in TRA:
                muestras.append((x, z, True))
            elif c in CES:
                muestras.append((x, z, False))

    n_tra = sum(1 for _, _, t in muestras if t)
    n_ces = len(muestras) - n_tra
    print("=" * 74)
    print("  LA REGLA DEL TRAMADO")
    print("=" * 74)
    print("")
    print(f"  pixeles de la pista: {len(muestras)}")
    print(f"    de tramado:        {n_tra}  ({100.0 * n_tra / len(muestras):.1f}%)")
    print(f"    de cesped limpio:  {n_ces}")
    print("")
    print("  El paneo es 0, medido: vscroll = 128 en el frame 400 y la ley es")
    print("  pan_y = 128 - vscroll.")
    print("")
    print("  REGLA                      acierta    de esos     falla    cesped")
    print("                              tramado    mas            de    marcado")
    print("                                                          mal")

    reglas = {
        "x par (abs(x)%2 < 1)": lambda x, z: (abs(x) % 2) < 1.0,
        "z par (abs(z)%2 < 1)": lambda x, z: (abs(z) % 2) < 1.0,
        "damero (x+z) par": lambda x, z: ((int(x) + int(z)) % 2) == 0,
        "damero (x-z) par": lambda x, z: ((int(x) - int(z)) % 2) == 0,
        "damero (x+z) impar": lambda x, z: ((int(x) + int(z)) % 2) == 1,
        "tile par (x//8 par)": lambda x, z: (int(abs(x) // TILE) % 2) == 0,
        "tile par (z//8 par)": lambda x, z: (int(abs(z) // TILE) % 2) == 0,
        "mitad de tile en x": lambda x, z: (abs(x) % TILE) < TILE / 2,
        "mitad de tile en z": lambda x, z: (abs(z) % TILE) < TILE / 2,
        "dentro del tile, x<4": lambda x, z: (abs(x) % TILE) < 4.0,
        "y z>0 solo": lambda x, z: z > 0 and ((int(x) + int(z)) % 2) == 0,
    }

    mejor = None
    for nombre, f in reglas.items():
        bien = sum(1 for x, z, t in muestras if f(x, z) == t)
        falsos = sum(1 for x, z, t in muestras if f(x, z) and not t)
        pc = 100.0 * bien / len(muestras)
        marca = ""
        if mejor is None or pc > mejor[1]:
            mejor = (nombre, pc, falsos)
        print(f"  {nombre:28s} {pc:6.2f}%  {bien:8d}   {falsos:6d}   {100.0 * falsos / len(muestras):6.2f}%")

    print("")
    print(f"  la mejor de estas reglas llega al {mejor[1]:.2f}%")
    print("")
    if mejor[1] > 95.0:
        print("  FUNCIONA: " + mejor[0])
        print("  Con esa regla el tramado se puede generar para cualquier paneo.")
    else:
        print("  NINGUNA de las reglas binarias simples llega al 95%.")
        print("  Y eso es un resultado, no un fallo: significa que el tramado NO")
        print("  sale de una regla de paridad sobre la posicion en el mundo.")
        print("")
        print("  Lo mas probable, dado lo que dice el ROM (que el tramado es un")
        print("  color de paleta al lado del cesped), es que depende de QUE TILE")
        print("  USA CADA ZONA, y eso hay que leerlo del mapa de Mode 7, que")
        print("  necesita el emulador.")


if __name__ == "__main__":
    main()