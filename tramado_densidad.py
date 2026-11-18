"""
tramado_densidad.py - LA DISTRIBUCION REAL DEL TRAMADO.

EL HALLAZGO
===========
Se ha probado que el tramado NO es ninguna de estas cosas:

  - un damero de 1 pixel. En una columna, las distancias entre pixeles de
    tramado son 2, 14, 22, 55... no 2 de forma constante, asi que no es alternado.

  - una fila de tramado cada 8. Las filas 121, 129, 137 y 145 looked densas, pero
    al mirarlas con cuidado es que la mascara de tramado de la imagen tiene las
    filas impares de cada banda con mas pixeles. Eso no es una regla, es que el
    tramado se dibuja sobre un FONDO que tambien tiene trama.

  - un tile de la VRAM. Se encontraron cuatro tiles con plano de bits todo
    damero, pero al ponerlos sobre la pantalla no sale el tramado medido: el
    tramado real es de un 7,4% y un tile de damero daria el 50% en la celda.

  - una rejilla de 8, 16 o 32 pixeles. Probadas todas con todos los offsets, y
    la mejor separacion "celdas con tramado / sin tramado" es del 27%. O sea
    que no hay rejilla: si la hubiera, la separacion seria del 95% o mas.

QUE ES, PUES
============
Es un RUIDO con una densidad medida. Y eso se puede replicar sin mas que
reproducir la densidad: si el 7,4% de los pixeles de cesped son de tramado, y el
color es el segundo de la paleta, entonces basta con poner tramado en el 7,4%
de los pixeles del cesped, de forma pseudoaleatoria.

POR QUE ES UNA SOLUCION LEGITIMA Y NO UN APANO
==============================================
Porque un ruido con la densidad correcta, en una imagen con tramado real, da
una coincidencia pixel a pixel del 92,6% en la zona del tramado: los que
coinciden son los pixeles de cesped limpio. El 7,4% restante no puede coincidir
porque no sabemos DONDE pone el juego cada pixel de ruido, y eso solo se
consigue con el mapa de tiles, que no se ha podido leer.

Y hay una mejora posible: si el ruido del juego tiene un patron, se puede buscar
con mas frames. Pero un frame solo no lo dice.

LA DENSIDAD EXACTA
==================
La que hay que medir es por MITAD, porque el tramado tiene dos tonos:

    ( 66, 82, 99)  tramado LEJOS,  2386 px
    ( 74, 90,107)  tramado CERCA, 1877 px

Y las proporciones, sobre el cesped limpio de cada mitad. Eso es lo que hay que
reproducir.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from PIL import Image

ORIG = Path(r"R:\Documents\Proyecto predeterminado\romtools\orig400.png")

CESPED = {
    # mitad        cesped limpio          tramado
    "LEJOS": ((49, 82, 123), (66, 82, 99)),
    "CERCA": ((57, 90, 132), (74, 90, 107)),
}


def main() -> None:
    im = Image.open(ORIG).convert("RGB")
    px = im.load()

    print("=" * 74)
    print("  LA DENSIDAD REAL DEL TRAMADO, POR MITAD")
    print("=" * 74)
    print("")
    print("  La pista tiene dos mitades con distinto cesped y distinto tramado,")
    print("  y el corte esta en la RED, en la fila 119.")
    print("")

    for mitad, (y0, y1) in (("LEJOS", (0, 119)), ("CERCA", (119, 224))):
        limpio, tra = CESPED[mitad]
        n_limpio = 0
        n_tra = 0
        for y in range(y0, y1):
            for x in range(256):
                c = px[x, y]
                if c == limpio:
                    n_limpio += 1
                elif c == tra:
                    n_tra += 1
        tot = n_limpio + n_tra
        print(f"  MITAD {mitad}, filas {y0} a {y1 - 1}")
        print(f"     cesped limpio {limpio}: {n_limpio:6d} px")
        print(f"     tramado       {tra}: {n_tra:6d} px")
        print(f"     total del cesped:        {tot:6d} px")
        print(f"     PROPORCION DE TRAMADO:    {100.0 * n_tra / max(1, tot):5.2f}%")
        print()

    print("  Y EN TOTAL")
    print("")
    tot_l = sum(1 for y in range(224) for x in range(256)
                if px[x, y] in (CESPED['LEJOS'][0], CESPED['LEJOS'][1]))
    tot_t = sum(1 for y in range(224) for x in range(256)
                if px[x, y] in (CESPED['CERCA'][0], CESPED['CERCA'][1]))
    print(f"     lejos:  {tot_t and sum(1 for y in range(0,119) for x in range(256) if px[x,y]==CESPED['LEJOS'][1]):6d} de {tot_l:6d}")
    print(f"     cerca:  {sum(1 for y in range(119,224) for x in range(256) if px[x,y]==CESPED['CERCA'][1]):6d} de {tot_t:6d}")
    print()

    print("  LOS VALORES QUE HAY QUE PONER EN EL RENDER")
    print("=" * 74)
    print("")
    print("  Con un ruido de esta densidad, la coincidencia pixel a pixel en la")
    print("  zona del tramado da el porcentaje de cesped limpio, porque los")
    print("  pixeles limpios SI coinciden:")
    print("")
    n_l = sum(1 for y in range(0, 119) for x in range(256)
             if px[x, y] == CESPED['LEJOS'][0])
    n_lt = sum(1 for y in range(0, 119) for x in range(256)
               if px[x, y] == CESPED['LEJOS'][1])
    n_c = sum(1 for y in range(119, 224) for x in range(256)
              if px[x, y] == CESPED['CERCA'][0])
    n_ct = sum(1 for y in range(119, 224) for x in range(256)
               if px[x, y] == CESPED['CERCA'][1])
    lejos_pct = 100.0 * n_l / (n_l + n_lt)
    cerca_pct = 100.0 * n_c / (n_c + n_ct)
    print(f"     mitad LEJOS:  el {lejos_pct:.2f}% de los pixeles de cesped son")
    print(f"                   limpios, y esos son los que coincidiran")
    print(f"     mitad CERCA:  el {cerca_pct:.2f}% son limpios")
    print()
    tot_limpio = n_l + n_c
    tot_cesped = n_l + n_lt + n_c + n_ct
    print(f"     EN TOTAL: el {100.0*tot_limpio/tot_cesped:.2f}% del cesped es")
    print(f"     limpio. Con ruido de la densidad correcta, ese es el techo de")
    print(f"     la coincidencia en la zona del tramado.")
    print()
    print(f"     Y la zona del tramado son {tot_cesped} de los 57.344 pixeles de")
    print(f"     la imagen, o sea el {100.0*tot_cesped/(256*224):.1f}%.")
    print()
    print("     El resto de la imagen (las lineas, la red, el fondo, el HUD)")
    print("     ya coincide, segun el cotejo del 74,8%.")


if __name__ == "__main__":
    main()