"""
autocorr.py - EL TRAMADO TIENE PERIODO O NO. MEDIDO, NO ADIVINADO.

POR QUE ESTE SCRIPT
===================
El tramado son 4.263 px, el 7,4% de la imagen, y despues de arreglar el agujero
del fondo es el 49% de TODO el error que queda. O sea que es lo unico que
importa ahora.

Hasta ahora se ha probado "rejillas de 4, 8, 16 y 32 pixeles con todos los
desplazamientos" y lo mejor era del 27%. Pero eso era con rejillas CUADRADAS en
la pantalla, y hay una razon por la que es facil que falle: en MODO 7 la
superficie se dibuja a traves de una transformada, y una textura de 8x8 pixeles
en el TILE se RE MUESTREA al proyectarla. O sea que el patron en la pantalla no
tiene por que ser un cuadrado.

Aqui no se supone nada. Se hace la autocorrelacion de verdad, y ademas en el
espacio de la PANTALLA y en el espacio del MUNDO:

    - en pantalla: puede que el periodo sea (dx, dy) en pixeles
    - en el mundo: puede que el periodo sea (mx, mz) en METROS, y entonces al
      proyectarlo sale un patron que parece irregular pero que en realidad es
      regular

Que es lo que distingue a un patron de periodico de un ruido.

EL RESULTADO DICE QUE HACER
==========================
Si sale un periodo claro, el tramado se dibuja con una tabla y el 7,4% entra
entero. Si no sale ninguno, el tramado es ruido de verdad y hay que decirlo, no
inventar un patron que cuadre a medias.
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

ORIG = Path(r"K:\Documents\Proyecto predeterminado\romtools\orig400.png")

TRAMADO = {(66, 82, 99): "lejos", (74, 90, 107): "cerca"}
CESPED = {(49, 82, 123): "lejos", (57, 90, 132): "cerca"}
LINEA = {(148, 148, 165): "lejos", (181, 181, 198): "cerca"}

# La camara, de src/render/camera.gd. Con pan 0 y la ventana de 256x224 el
# mapeo se simplifica mucho: y_far = 47 y y_near = 205, y como _Y_FAR = 47 y
# _Y_NEAR = 205, la fila de la ventana ES la fila de referencia.
U_RED = 111.23
C_VERT = 81344.0
Y_HORIZONTE = -613.8
ANCHO_REAL = 10.97
CX = 126.5


def separacion(y: float) -> float:
    return 209.0 + 2.0 * ((y - 127.0) // 10.0)


def z_de_y(y: float) -> float:
    return U_RED - C_VERT / (y - Y_HORIZONTE)


def x_de_px(px: float, y: float) -> float:
    return (px - CX) / (separacion(y) / ANCHO_REAL)


def main() -> None:
    im = Image.open(ORIG).convert("RGB")
    p = im.load()
    w, h = im.size

    # La mascara: 1 si es tramado, 0 si es cesped limpio de la misma mitad.
    # Se separa por mitades porque los dos tramados son de dos tonos distintos.
    mask = [[0] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            if p[x, y] in TRAMADO:
                mask[y][x] = 1

    n = sum(sum(r) for r in mask)
    print("=" * 74)
    print("  EL TRAMADO TIENE PERIODO?")
    print("=" * 74)
    print("")
    print(f"  pixeles de tramado: {n} de {w*h}  ({100.0*n/(w*h):.2f}%)")
    print("")

    # ---------------------------------------------------------------- pantalla
    print("  1. AUTOCORRELACION EN LA PANTALLA (dx, dy en pixeles)")
    print("")
    print("     La correlacion de un patron consigo mismo vale 100%. La de ruido")
    print("     vale la densidad, o sea el 8%. Asi que:")
    print("")
    print("       por encima del 30%  ->  hay periodo, y sirve")
    print("       entre 8 y 30%       ->  hay algo, pero no es un patron limpio")
    print("       cerca del 8%        ->  es ruido")
    print("")
    res_pant = []
    for dy in range(0, 33):
        for dx in range(0, 33):
            if dx == 0 and dy == 0:
                continue
            c = tot = 0
            for y in range(0, h - dy):
                for x in range(0, w - dx):
                    a = mask[y][x]
                    b = mask[y + dy][x + dx]
                    if a == 0 and b == 0:
                        continue
                    tot += 1
                    if a == b:
                        c += 1
            if tot > 4000:
                res_pant.append((100.0 * c / tot, dx, dy))
    res_pant.sort(reverse=True)
    print("     los 20 mejores desplazamientos:")
    print("")
    print("        %   dx   dy      que pone")
    for pct, dx, dy in res_pant[:20]:
        print(f"      {pct:5.1f}%  {dx:3d}  {dy:3d}")
    print("")
    mejor = res_pant[0][0]
    print(f"     el mejor es del {mejor:.1f}%.")
    if mejor > 95.0:
        print("     O SEA QUE HAY UN PERIODO EXACTO. Con eso el tramado se")
        print("     dibuja con una tabla y el 7,4% entra entero.")
    elif mejor > 30.0:
        print("     Hay algo de periodo, pero no exacto. Habria que ver si es")
        print("     el re-muestreo de Modo 7, que es el caso del punto 2.")
    else:
        print("     Nada por encima del 30%, o sea que en la pantalla NO es un")
        print("     patron. Queda el mundo, que es el punto 2.")
    print()

    # ---------------------------------------------------------------- mundo
    print("  2. AUTOCORRELACION EN EL MUNDO (dx, dy en METROS)")
    print("")
    print("     Si el tramado es una textura pegada a la pista, al proyectarla")
    print("     sale un patron que en la pantalla parece irregular. Y se")
    print("     encuentra buscando el periodo en METROS, que es donde vive.")
    print("")
    print("     Nota: se recorre en el mundo, no en la pantalla, asi que cada")
    print("     punto se indexa por su z y su x en metros.")
    print("")

    # El mundo se recorre fila a fila de la pantalla, y para cada fila se
    # calcula el paso en x que hace avanzar mx metros.
    filas = []
    for y in range(h):
        z = z_de_y(y)
        paso = ANCHO_REAL / separacion(y)   # metros por pixel
        filas.append((z, paso))

    res_mundo = []
    for dmz in [i * 0.05 for i in range(1, 61)]:      # 0,05 a 3,00 m
        for dmx in [i * 0.05 for i in range(1, 61)]:
            c = tot = 0
            for y in range(h):
                z, paso = filas[y]
                if abs(z - dmz) > 30.0:
                    continue
                z2 = z - dmz
                # la fila equivalente en la otra profundidad
                y2 = Y_HORIZONTE + C_VERT / (U_RED - z2)
                if not (0 <= y2 < h):
                    continue
                paso2 = ANCHO_REAL / separacion(y2)
                # cada cuanto el patron se repite en x segun el paso
                npx = dmx / paso          # en la fila original, cuantos px
                if npx < 1.0:
                    continue
                for x in range(0, w):
                    x2 = x + npx
                    if x2 >= w:
                        break
                    a = mask[y][x]
                    b = mask[int(y2)][int(x2)]
                    if a == 0 and b == 0:
                        continue
                    tot += 1
                    if a == b:
                        c += 1
            if tot > 3000:
                res_mundo.append((100.0 * c / tot, dmx, dmz))
    res_mundo.sort(reverse=True)
    print("     los 15 mejores periodos del mundo:")
    print("")
    print("          %    dx (m)   dz (m)")
    for pct, dmx, dmz in res_mundo[:15]:
        print(f"       {pct:5.1f}%    {dmx:6.2f}   {dmz:6.2f}")
    print()
    if res_mundo:
        mb = res_mundo[0][0]
        print(f"     el mejor del mundo es del {mb:.1f}%.")
        if mb > 95.0:
            print("     O SEA QUE EL TRAMADO ES UNA TEXTURA EN EL MUNDO. Con el")
            print("     periodo ese se dibuja mirando la textura, y el 7,4% entra")
            print("     entero Y ademas se mueve con el paneo, que es lo que hace")
            print("     el original.")
        else:
            print("     Y tampoco sale un periodo en el mundo.")
    print()

    # ---------------------------------------------------------------- celdas
    print("  3. LA REJILLA DE CELDAS, QUE ES LO QUE DICHA EL MODO 7")
    print("")
    print("     El mapa de Modo 7 son celdas de 8x8 pixeles de pantalla. Si cada")
    print("     celda es UN TILE y el tile se dibuja 1:1, entonces el patron tiene")
    print("     que ser 8x8 en la pantalla. Y en el punto 1 se ha visto que no.")
    print("")
    print("     O sea que o las celdas no son de 8, o el tile se re-muestrea. Se")
    print("     comprueba mirando cuantas celdas de 8x8 hay PURIAMENTE tramado o")
    print("     PURIAMENTE limpio. Si las celdas fueran un tile, cada celda seria")
    print("     de un tipo o del otro, no una mezcla.")
    print("")
    from collections import Counter
    cnt = Counter()
    for gy in range(h // 8):
        for gx in range(w // 8):
            t = 0
            tot = 0
            for y in range(gy * 8, gy * 8 + 8):
                for x in range(gx * 8, gx * 8 + 8):
                    c = p[x, y]
                    if c in TRAMADO:
                        t += 1
                        tot += 1
                    elif c in CESPED:
                        tot += 1
            if tot < 20:
                continue
            cnt[t] += 1
    print("     celdas de 8x8 SEGUN cuantos px de tramado tienen:")
    print("")
    print("        px de tramado   celdas   que seria")
    for t, c in sorted(cnt.items()):
        et = "solo tramado" if t == 64 else (
            "solo limpio" if t == 0 else "MEZCLA")
        print(f"        {t:6d}          {c:5d}    {et}")
    print()
    print("     Si casi todas fueran MEZCLA, las celdas de 8x8 NO son tiles, y")
    print("     por tanto el tramado no sale de un tile de la VRAM.")


if __name__ == "__main__":
    main()