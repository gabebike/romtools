"""
tramado_mundo2.py - LA REGLA DEL TRAMADO EN COORDENADAS DE MUNDO, CON EL OFFSET
DE LA PANTALLA CORRECTO.

POR QUE ESTE
============
El intento anterior (regla_tramado.py) agrupo el tramado en celdas de 8x8 EN
PANTALLA, y salio que el 94% de los pixeles cae en celdas con 4 o mas de
tramado, sin ninguna separacion clara entre tiles con tramado y tiles sin
tramado. Y las celdas dibujadas salen como puntos dispersos, no como dameros.

Eso significa que la rejilla de 8x8 de la PANTALLA no es la rejilla del mundo.
Y tiene sentido: si el juego dibuja la pantalla a 256x224 y la amplia al doble,
un tile de 8x8 del mundo ocupa 16x16 de pantalla, no 8x8.

PERO HAY UNA FORMA DE AVERIGUARLO SIN SUPONER
=============================================
El escalado del juego en el video es de 2x. Si el video esta al doble, entonces
la rejilla del mundo es de 16 pixeles de pantalla. Y el tramado de 8.4% de la
pantalla, en una rejilla de 16, son celdas de 256 pixeles con unos 21 de tramado,
que es justo el 8.4%. O SEA QUE LA REJILLA ES DE 16 Y NO DE 8.

Y eso se COMPRUEBA: se prueban las tres hipotesis de escala (8, 16, y la que
salga) y se mira cual separa bien las celdas en "con tramado" y "sin tramado".
Una separacion buena es bimodal: muchas celdas en 0 y muchas en un valor alto, y
poco en medio.

ADEMAS HAY QUE TENER EN CUENTA EL OFFSET
=========================================
Con vscroll = 128 y centerY = 56, el origen del mundo NO esta en la esquina de
la pantalla. El offset se busca barriendo los 16x16 desplazamientos posibles, y
se elige el que mejor bimodalidad da.

LA CONCLUSIÓN ESTA EN LOS DATOS, NO EN LA SUPUESTA
==================================================
Si sale que la rejilla de 16 con un offset concreto separa las celdas de forma
limpia, ESA es la rejilla, y el tramado es un tile de 16x16 del mundo. Y el
render tiene que usar la misma.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from PIL import Image

ORIG = Path(r"R:\Documents\Proyecto predeterminado\romtools\orig400.png")

TRA = {(66, 82, 99), (74, 90, 107)}


def mascara(im: Image.Image) -> set:
    px = im.load()
    return {(x, y) for y in range(224) for x in range(256)
            if px[x, y] in TRA}


def celdas(m: set, paso: int, dx: int, dy: int) -> Counter:
    c = Counter()
    for x, y in m:
        c[((x - dx) // paso, (y - dy) // paso)] += 1
    return c


def bimodalidad(c: Counter) -> tuple:
    """Que tan bien separa 'celdas con tramado' de 'celdas sin'.

    Devuelve (fraccion de celdas vacias, fraccion con mucho tramado, cuanto de
    tramado se pierde al poner el corte en medio).
    """
    if not c:
        return 0.0, 0.0, 1.0
    vals = sorted(c.values())
    n = len(vals)
    # el corte optimo es donde el salto de la lista ordenada es mayor
    mejor_salto = 0
    corte = vals[0]
    for i in range(n - 1):
        salto = vals[i + 1] - vals[i]
        if salto > mejor_salto:
            mejor_salto = salto
            corte = vals[i]
    vacias = sum(1 for v in vals if v <= corte) / n
    llenas = sum(1 for v in vals if v > corte) / n
    # cuanto tramado se pierde con ese corte
    dentro = sum(v for v in vals if v <= corte)
    total = sum(vals)
    return vacias, llenas, dentro / max(1, total)


def main() -> None:
    im = Image.open(ORIG).convert("RGB")
    m = mascara(im)
    total = len(m)
    print("=" * 74)
    print("  LA REJILLA DEL TRAMADO: ¿ES DE 8, DE 16, O DE OTRO TAMANO?")
    print("=" * 74)
    print("")
    print(f"  pixeles de tramado: {total}  ({100.0*total/(256*224):.1f}% de la imagen)")
    print("")
    print("  El juego dibuja a 256x224. En el video esta al 2x. Si un tile de 8x8")
    print("  del mundo ocupa 16x16 de pantalla, la rejilla que hay que buscar es")
    print("  de 16, no de 8. Y eso es comprobable: con la rejilla correcta las")
    print("  celdas se separan en 'con tramado' y 'sin tramado'.")
    print("")

    print("  RESULTADO PARA CADA TAMANO DE REJILLA")
    print("")
    print("     rejilla  offset   celdas   vacias   llenas   tramado bien   calidad")
    mejor = None
    for paso in (4, 8, 16, 32):
        for dy in range(0, paso):
            for dx in range(0, paso):
                c = celdas(m, paso, dx, dy)
                if len(c) < 20:
                    continue
                vacias, llenas, bien = bimodalidad(c)
                # calidad: muchas celdas en cada grupo Y poco tramado mal asignado
                sep = min(vacias, llenas)
                calidad = sep * (1.0 - bien)
                if mejor is None or calidad > mejor[0]:
                    mejor = (calidad, paso, dx, dy, vacias, llenas, bien, len(c))
    q, paso, dx, dy, vacias, llenas, bien, nc = mejor
    print(f"     LA MEJOR: rejilla de {paso}, offset ({dx},{dy})")
    print(f"        celdas:               {nc}")
    print(f"        vacias:               {100*vacias:.1f}%")
    print(f"        con mucho tramado:    {100*llenas:.1f}%")
    print(f"        tramado bien asignado:{100*bien:.1f}%")
    print("")

    c = celdas(m, paso, dx, dy)
    vals = sorted(c.values())
    print(f"  EL HISTOGRAMA, CON REJILLA DE {paso} Y OFFSET ({dx},{dy})")
    print("")
    print("     tramado por celda   celdas")
    for v, k in sorted(Counter(c.values()).items()):
        if k >= 2:
            print(f"     {v:6d}             {k:6d}  " + "#" * min(56, k))
    print()

    print("  LAS CELDAS LLENAS, DIBUJADAS CON SUS VECINAS")
    print("")
    top = [k for k, v in c.items() if v >= 4]
    top.sort(key=lambda k: -c[k])
    mostrados = 0
    for (cx, cy) in top:
        if mostrados >= 2:
            break
        print(f"     celda ({cx},{cy})   tramado: {c[(cx,cy)]} de {paso*paso}")
        for r in range(paso):
            fila = ""
            for col in range(paso):
                x = cx * paso + dx + col
                y = cy * paso + dy + r
                fila += "X" if (x, y) in m else "."
            print(f"       {fila}")
        print()
        mostrados += 1

    print("  ¿QUE PROPORCION DE PIXELES DA CADA TILE?")
    print("")
    print("     Si un tile de damero de 1 pixel sobre un tile de 16x16, da")
    print("     128 de 256, o sea el 50%. Con el 8,4% medido, haria falta que")
    print("     solo 1 de cada 6 tiles fuera de damero.")
    print()
    print(f"     Las celdas con tramado tienen de media "
          f"{sum(v for v in c.values() if v >= 4) / max(1, len(top)):.1f} "
          f"pixeles, de {paso*paso} posibles.")
    print(f"     Y son {len(top)} celdas de tramado.")


if __name__ == "__main__":
    main()