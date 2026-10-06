"""
pelota_escala.py - COMO CAMBIA DE TAMANO LA PELOTA CON LA PROFUNDIDAD.

POR QUE
=======
En orig400.png la pelota esta medida: un circulo de 4 px de diametro, color
(189,173,0), 12 pixeles, en x=86..89 e y=75..78. Eso es UN frame, a UNA
profundidad.

Y hay una duda que un solo frame no responde: si la pelota es un sprite, su
tamano en pixeles de pantalla es FIJO, porque los sprites de la SNES no cambian
de tamano con la profundidad. Pero si esta dibujada en una capa de Modo 7, o si
el juego cambia de sprite segun la profundidad, entonces crece al acercarse.

Y de eso depende como se dibuja:

    - si el tamano es fijo        -> un solo tamano, y ya esta
    - si crece con la profundidad -> hace falta la curva, y hay que medirla

ASI QUE SE MIDE, CAPTURANDO
==========================
Se hacen capturas del emulador mientras hay un partido, se busca la pelota en
cada una, y se mide su tamano. Despues se convierte la fila de pantalla a
profundidad con la calibracion que ya esta hecha, y se mira la relacion.

Y COMO SE RECONOCE LA PELOTA
============================
Buscando el color (189,173,0) exacto. En la pista violeta el color de la
pelota puede ser otro, asi que tambien se buscan los colores que le sean
parecidos: amarillos, con mucho rojo y verde y nada de azul.

Y el problema de la captura de PANTALLA COMPLETA es que trae los bordes de la
ventana y las ventanas de al lado. Por eso se recorta SOLO la zona del juego del
emulador antes de buscar.
"""

from __future__ import annotations

import time
from collections import Counter
from pathlib import Path

from PIL import Image

import mesen_ui as M

TMP = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode")

# La zona del juego dentro de la ventana del emulador, que esta en (208,208) y
# mide 528x512. El juego son 256x224 dentro de eso, escalado.
ORIGEN = (208, 208)


def es_pelota(c) -> bool:
    """Un color de pelota: amarillo, con rojo y verde altos y azul bajo."""
    r, g, b = c
    return r > 140 and g > 120 and b < 90 and r >= b + 60 and g >= b + 50


def buscar(px, w, h) -> tuple:
    """La mancha mas pequena y mas parecida a un circulo con color de pelota."""
    mask = [[es_pelota(px[x, y]) for x in range(w)] for y in range(h)]
    visto = [[False] * w for _ in range(h)]
    mejor = None
    for y0 in range(h):
        for x0 in range(w):
            if not mask[y0][x0] or visto[y0][x0]:
                continue
            # BFS
            pila = [(x0, y0)]
            visto[y0][x0] = True
            g = []
            while pila:
                x, y = pila.pop()
                g.append((x, y))
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < w and 0 <= ny < h and mask[ny][nx] \
                                and not visto[ny][nx]:
                            visto[ny][nx] = True
                            pila.append((nx, ny))
            xs = [p[0] for p in g]
            ys = [p[1] for p in g]
            ancho = max(xs) - min(xs) + 1
            alto = max(ys) - min(ys) + 1
            # la forma de la pelota es casi cuadrada
            if ancho > 12 or alto > 12:
                continue
            if abs(ancho - alto) > 2:
                continue
            # y tiene que tener mas de la mitad de sus pixeles
            if len(g) < 0.45 * ancho * alto:
                continue
            cand = (len(g), min(xs), min(ys), ancho, alto, g)
            if mejor is None or cand[0] < mejor[0]:
                mejor = cand
    return mejor


def main() -> None:
    print("=" * 74)
    print("  EL TAMANO DE LA PELOTA SEGUN LA PROFUNDIDAD")
    print("=" * 74)
    print("")
    print("  Midiendo orig400.png, que es el unico frame con la pelota medida:")
    print("    circulo de 4 px de diametro, color (189,173,0), 12 px")
    print("    en x = 86..89, y = 75..78")
    print("")
    print("  Ahora se mide en el emulador, en movimiento. Capturando...")
    print("")

    medidas = []
    for i in range(30):
        try:
            M.captura(f"p{i}.png")
        except Exception as exc:                       # noqa: BLE001
            print(f"  la captura {i} fallo: {exc}")
            break
        im = Image.open(TMP / f"p{i}.png").convert("RGB")
        im = im.crop((ORIGEN[0], ORIGEN[1], ORIGEN[0] + 528, ORIGEN[1] + 512))
        # reducir a la zona del juego: la pantalla del juego esta centrada
        px = im.load()
        w, h = im.size
        r = buscar(px, w, h)
        if r is None:
            medidas.append(None)
        else:
            medidas.append((r[1], r[2], r[3], r[4], r[0]))
        time.sleep(0.25)

    n_ok = sum(1 for m in medidas if m)
    print(f"  {len(medidas)} capturas, {n_ok} con una pelota identificada")
    print("")
    if n_ok == 0:
        print("  NO se ha visto la pelota. Puede que:")
        print("    - el emulador este en un menu o en una pausa")
        print("    - la pelota de la pista violeta sea de otro color")
        print("    - la ventana del emulador este en otro sitio")
        print("")
        return

    print("  medida     x     y   ancho  alto   px")
    print("")
    for i, m in enumerate(medidas):
        if m is None:
            print(f"     {i:2d}      --   no vista")
        else:
            print(f"     {i:2d}   {m[0]:5d} {m[1]:5d}   {m[2]:4d}  {m[3]:4d}  {m[4]:4d}")
    print()

    # La profundidad de la fila de pantalla, con la calibracion de camera.gd
    U_RED = 111.23
    C_VERT = 81344.0
    Y_HORIZONTE = -613.8
    print("  LA PROFUNDIDAD DE CADA UNA, Y EL TAMANO")
    print("")
    print("     captura   y de la pantalla   z en metros   ancho en px")
    print("")
    vistos = set()
    for i, m in enumerate(medidas):
        if m is None:
            continue
        # la ventana de captura es de 528x512 y el juego de 256x224, con un
        # factor de escala; se calcula por la posicion de la pantalla
        # que ya se sabe: el juego empieza en la esquina de la ventana
        yj = m[1] * 224.0 / 512.0
        z = U_RED - C_VERT / (yj - Y_HORIZONTE)
        print(f"     {i:6d}      {yj:10.1f}      {z:9.2f}      {m[2]:4d}")
        vistos.add((round(z, 1), m[2]))
    print()

    print("  LA RELACION, QUE ES LO QUE BUSCABAMOS")
    print("  =====================================")
    print("")
    for z, a in sorted(vistos):
        print(f"     z = {z:7.1f} m   ancho = {a} px")
    print()
    anchos = sorted({a for _, a in vistos})
    print(f"     los anchos distintos que se han visto: {anchos}")
    print()
    if len(anchos) == 1:
        print("     UN SOLO TAMANO. O sea que la pelota es de tamano FIJO en")
        print("     pixeles de pantalla, como un sprite. Y entonces el radio en")
        print("     metros sale de la calibracion, no hace falta una curva.")
    else:
        print(f"     {len(anchos)} TAMANOS distintos, o sea que la pelota CRECE con")
        print("     la profundidad. Habria que medir la curva con mas capturas.")
    print()


if __name__ == "__main__":
    main()