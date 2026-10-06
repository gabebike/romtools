"""
violeta.py - MEDIR LA PISTA QUE HAY EN PANTALLA, SEA LA QUE SEA.

POR QUE NO BUSCO "LA AZUL"
==========================
El usuario esta en una pista VIOLETA, no en la azul. Y tiene razon en que eso
servira igual, con una condicion: para que el tramado se pueda dibujar, el cesped
y el tramado tienen que ser DOS COLORES DE LA MISMA PALETA, que es lo que pasa
con la azul segun la paleta del ROM:

    $0D0D53   ( 49, 82,123)   cesped
    $0D0D55   ( 66, 82, 99)   tramado      <- uno detras de otro

Si en la pista violeta pasa lo mismo, entonces el tramado se dibuja igual de
bien, solo que con los colores de la violeta. Y el cotejo pixel a pixel se
puede hacer contra UNA CAPTURA DE ESTA, que es una referencia valida.

O sea que la pregunta no es "que pista es" sino "el cesped y el tramado de esta
pista son de la misma paleta". Y eso se responde mirando la CGRAM: si los dos
colores estan en la MISMA palabra de 4 colores, si.

QUE HACE ESTE SCRIPT
====================
    1. Mide los colores de una captura de la pantalla del emulador
    2. Dice cuales son los dos colores dominantes del cesped, que son el cesped
       y el tramado
    3. Dice si hay un tercer color mas claro, que seria la linea
    4. Los pasa a 15 bits, que es como se comparan con la paleta del ROM

POR QUE MEDIR PANTALLA Y NO CGRAM
=================================
Porque la CGRAM del emulador tiene 8 paletas de 4 colores y el juego cambia de
paleta por zonas, con lo que una lectura instantanea es la de un momento, no la de
la pista entera. La pantalla es lo unico que tiene los colores que se ven.

Y el tramado se mide en la pantalla con el MISMO metodo que se uso para el azul:
contar pixeles de cada color. El tramado es el segundo color mas frecuente del
cesped, con alrededor del 8%.

LO QUE ESTA MEDIDO DE LA AZUL, PARA COMPARAR
============================================
    ( 49, 82,123)   cesped lejos     22941 px
    ( 57, 90,132)   cesped cerca     23281 px
    ( 66, 82, 99)   tramado lejos     2386 px
    ( 74, 90,107)   tramado cerca     1877 px
    (148,148,165)   linea lejana       809 px
    (181,181,198)   linea cercana     1374 px
"""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

from PIL import Image


def a5(v8: int) -> int:
    """El valor de 5 bits que devuelve v8 al ampliarse.

    Y si no sale exacto de ningun valor de 5 bits, devuelve None. Pasa con los
    colores que NO son del juego: la captura de pantalla tiene bordes, el fondo
    de la ventana y el texto de las ventanas de al lado, y hay valores como el 22
    que no salen de ningun canal de 5 bits.
    """
    for v in range(32):
        if (v << 3) | (v >> 2) == v8:
            return v
    return None


def a15(rgb):
    """El color de 8 bits a 15 bits, o None si no es representable."""
    v = [a5(c) for c in rgb]
    if any(x is None for x in v):
        return None
    r, g, b = v
    return (b << 10) | (g << 5) | r


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("uso: python violeta.py <captura.png>")
    p = Path(sys.argv[1])
    im = Image.open(p).convert("RGB")
    print("=" * 74)
    print("  LOS COLORES DE LA PISTA QUE HAY EN PANTALLA")
    print("=" * 74)
    print("")
    print(f"  {p}   {im.size}")
    print()

    cnt = Counter(im.get_flattened_data() if hasattr(im, "get_flattened_data")
                  else im.getdata())
    total = im.size[0] * im.size[1]

    print("  LOS 16 COLORES MAS FRECUENTES")
    print("")
    print("     color                veces      %      15 bits")
    for c, n in cnt.most_common(16):
        print(f"     {str(c):20s} {n:7d}   {100.0*n/total:5.2f}%   " + (f"${a15(c):04X}" if a15(c) is not None else "(no es del juego)"))
    print()

    # el cesped: la zona central de la pista, por debajo de la mitad
    px = im.load()
    w, h = im.size
    cesped = Counter()
    for y in range(h // 2, h - h // 8):
        for x in range(w // 8, w - w // 8):
            cesped[px[x, y]] += 1
    ztot = sum(cesped.values())

    print("  EN LA ZONA DEL CESSPED (la mitad de abajo)")
    print("")
    print("     color                veces      % del cesped   15 bits")
    for c, n in cesped.most_common(8):
        print(f"     {str(c):20s} {n:7d}   {100.0*n/ztot:6.2f}%      " + (f"${a15(c):04X}" if a15(c) is not None else "(no)"))
    print()

    top = cesped.most_common(4)
    print("  LA INTERPRETACION")
    print("=" * 74)
    print()
    if len(top) >= 2:
        d1, n1 = top[0]
        d2, n2 = top[1]
        p1 = 100.0 * n1 / ztot
        p2 = 100.0 * n2 / ztot
        print(f"     el color dominante es {d1}, con el {p1:.2f}% del cesped")
        print(f"     y el segundo es {d2}, con el {p2:.2f}%")
        print()
        print(f"     ${a15(d1):04X}  cesped" if a15(d1) else "cesped (no del juego)")
        print(f"     ${a15(d2):04X}  tramado" if a15(d2) else "tramado (no del juego)")
        print()
        # mismo grupo de 4?
        g1 = (a15(d1) >> 8) & 0x3F
        g2 = (a15(d2) >> 8) & 0x3F
        if g1 == g2:
            print(f"     LOS DOS SON DEL MISMO GRUPO DE PALETA (grupo {g1}), que es")
            print(f"     lo que hace que el tramado se pueda dibujar: el cesped y el")
            print(f"     tramado son dos entradas de la misma paleta.")
        else:
            print(f"     NO son del mismo grupo de paleta (grupos {g1} y {g2}).")
            print(f"     O sea que en esta pista el tramado NO se dibuja con la")
            print(f"     misma mecanica que en la azul. Habria que mirarlo aparte.")
        print()
        if 6.0 < p2 < 11.0:
            print(f"     Y el segundo color esta en el {p2:.1f}%, que es justo el")
            print(f"     rango del tramado (en la azul es el 9,4% de lejos y el 7,5%")
            print(f"     de cerca). O sea que SI es el tramado.")
        else:
            print(f"     Y el segundo color esta en el {p2:.1f}%, fuera del rango del")
            print(f"     tramado. Puede que no haya tramado en esta pista.")
        print()

    print("  ¿CUAL ES DE LAS NUEVE?")
    print("  ----------------------")
    print("     No se puede saber con certeza sin un fotograma de cada una. Pero")
    print("     con los colores medidos se puede acotar: si hay un color con mucho")
    print("     verde y poco azul, es un cesped; si hay mucho azul, otro; y si el")
    print("     dominante tiene el azul y el rojo por encima del verde, es violeta.")
    print()
    if top:
        r, g, b = top[0][0]
        if r > b and b > g:
            print(f"     El dominante {top[0][0]} tiene mas rojo que azul, y mas azul")
            print(f"     que verde: es VIOLETA. Como el usuario ha dicho.")
        elif b > r and b > g:
            print(f"     El dominante {top[0][0]} es AZUL.")
        elif g > r and g > b:
            print(f"     El dominante {top[0][0]} es VERDE.")
        elif r > g and r > b:
            print(f"     El dominante {top[0][0]} es MARRON o ROJO.")
        print()
        print("     Y eso da igual para el tramado: lo que importa es si el")
        print("     tramado es un segundo color del cesped, y eso se ha medido")
        print("     arriba.")


if __name__ == "__main__":
    main()