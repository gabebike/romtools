"""
tramado.py - DESCUBRIR LA REGLA DEL TRAMADO DEL CESSPED.

POR QUE ESTE
============
Es lo que impide que la pista sea pixel a pixel identica. Medido:

    el tramado son 4.263 px, el 7% de la imagen
    ( 66, 82, 99)  en la mitad LEJANA, sobre el cesped ( 49, 82,123)
    ( 74, 90,107)  en la mitad CERCANA, sobre el cesped ( 57, 90,132)

El problema de tambien es que el frame de referencia es UNO, y con un solo frame
no se puede saber si el tramado depende de la PANTALLA o del MUNDO. Y la
diferencia importa: la camara panea, asi que

    - si depende de la pantalla, el mismo pixel se)||ditte siempre igual y basta
      con copiar el frame
    - si depende del mundo, el pixel tramado cambia al panear y hay que sacar
      la regla, no la foto

Como no se puede saver sin el emulador, lo que se hace aqui es medir la
ESTRUCTURA del patron en el frame que hay: si hay periodo, de cuanto es, y si
el mismo motivo se repite. Eso es lo que dice si la regla es simple o si hay
que ir al emulador.

LO QUE NO HACE
==============
No inventa la regla. Si el patron no tiene periodo claro, lo dice, y entonces
la unica via es entrar al emulador.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from PIL import Image

ORIG = Path(r"R:\Documents\Proyecto predeterminado\romtools\orig400.png")

CES_LEJOS = (49, 82, 123)
CES_CERCA = (57, 90, 132)
TRA_LEJOS = (66, 82, 99)
TRA_CERCA = (74, 90, 107)


def es_tramado(c) -> bool:
    return c == TRA_LEJOS or c == TRA_CERCA


def cargar() -> Image.Image:
    return Image.open(ORIG).convert("RGB")


def posiciones(im: Image.Image) -> list:
    """(x, y) de cada pixel de tramado."""
    p = im.load()
    return [(x, y) for y in range(224) for x in range(256) if es_tramado(p[x, y])]


def reparto_por_fila(pos: list) -> None:
    print("  REPARTO POR FILA")
    print("")
    print("     filas con tramado   pixeles   de cada color")
    por_fila = {}
    for x, y in pos:
        por_fila.setdefault(y, []).append(x)
    for y in sorted(por_fila):
        xs = por_fila[y]
        print(f"     {y:3d}..{y:3d}          {len(xs):4d}")
    print("")


def buscar_periodo_horizontal(im: Image.Image, y: int) -> None:
    """En una fila, buscar un periodo entre los pixeles de tramado."""
    p = im.load()
    xs = [x for x in range(256) if es_tramado(p[x, y])]
    if len(xs) < 4:
        print(f"  la fila y={y} solo tiene {len(xs)} pixeles de tramado")
        return
    print(f"  la fila y={y}, con {len(xs)} pixeles de tramado:")
    print(f"     x = {xs}")
    print("")
    # distancias entre pixeles consecutivos
    d = [xs[i + 1] - xs[i] for i in range(len(xs) - 1)]
    print("     distancias entre pixeles consecutivos:")
    print(f"        {Counter(d).most_common(12)}")
    print("")
    # Trying shifts
    print("     probando desplazamientos: si el motivo se repite, al desplazar")
    print("     los pixeles de tramado se solapan casi todos")
    for k in range(1, 17):
        n = len([1 for x in xs if x + k <= 255 and es_tramado(p[x + k, y])])
        marca = " <== periodo" if n > 0.7 * len(xs) else ""
        print(f"        +{k:2d} px: {n:3d} de {len(xs)} coinciden{marca}")
    print("")


def buscar_periodo_vertical(im: Image.Image, x: int) -> None:
    p = im.load()
    ys = [y for y in range(224) if es_tramado(p[x, y])]
    if len(ys) < 3:
        print(f"  la columna x={x} solo tiene {len(ys)} pixeles de tramado")
        return
    print(f"  la columna x={x}, con {len(ys)} pixeles de tramado:")
    print(f"     y = {ys}")
    print("")
    for k in range(1, 13):
        n = len([1 for y in ys if y + k <= 223 and es_tramado(p[x, y + k])])
        marca = " <== periodo" if n > 0.7 * len(ys) else ""
        print(f"        +{k:2d} px: {n:3d} de {len(ys)} coinciden{marca}")
    print("")


def buscar_por_modulo(im: Image.Image) -> None:
    """El tramado puede ser un motivo que se repite en una rejilla k x k."""
    print("  BUSCANDO UN MOTIVO QUE SE REPITA (rejilla k x k)")
    print("")
    print("  Para cada k se mide, de todo el cesped, cuantos pixeles con")
    print("  tramado hay en la clase (x mod k, y mod k). Si el tramado es un")
    print("  motivo de k x k repetido, hay una clase que se lleva practicamente")
    print("  todos los pixeles de tramado.")
    print("")
    p = im.load()
    pos = posiciones(im)
    for k in (2, 3, 4, 5, 6, 8):
        clases = Counter((x % k, y % k) for x, y in pos)
        top = clases.most_common(4)
        # de todas las clases posibles, cuantas hay y cuantas llevan tramado
        total_clases = k * k
        # cuanto cesped hay en cada clase
        cesped = Counter()
        for y in range(224):
            for x in range(256):
                if p[x, y] in (CES_LEJOS, CES_CERCA):
                    cesped[(x % k, y % k)] += 1
        # fraccion de tramado dentro de la clase que mas tiene
        mejor_ratio = 0.0
        mejor_clase = None
        for cl, n in clases.items():
            r = n / max(1, cesped[cl])
            if r > mejor_ratio:
                mejor_ratio = r
                mejor_clase = cl
        print(f"     k={k}:  clases con tramado = {len(clases)} de {total_clases}"
              f"   la mas llena ({mejor_clase}) tiene el "
              f"{100.0 * mejor_ratio:.0f}% del cesped de su clase")
        for cl, n in top:
            print(f"        clase {cl}: {n} pixeles de tramado de "
                  f"{cesped[cl]} de cesped  ({100.0 * n / max(1, cesped[cl]):.0f}%)")
    print("")


def mapa_visual(im: Image.Image) -> None:
    """Un dibujo del tramado, para verlo de un vistazo."""
    print("  MAPA DEL TRAMADO (X = tramado, . = cesped limpio)")
    print("  de y=100 a y=150, de x=14 a x=243, que es la pista entera")
    print("")
    p = im.load()
    cab = "      "
    for x in range(14, 244, 5):
        cab += str(x % 10)
    print(cab)
    for y in range(100, 151):
        fila = "   %3d " % y
        for x in range(14, 244):
            fila += "X" if es_tramado(p[x, y]) else "."
        print(fila)
    print()


def main() -> None:
    im = cargar()
    pos = posiciones(im)

    print("=" * 74)
    print("  EL TRAMADO DEL CESSPED: ESTRUCTURA")
    print("=" * 74)
    print("")
    print(f"  pixeles de tramado en el frame: {len(pos)}  "
          f"({100.0 * len(pos) / (256 * 224):.1f}% de la imagen)")
    cnt = Counter(c for c in (im.load()[x, y] for x, y in pos))
    print(f"  por color: {dict(cnt)}")
    print("")

    print("  EN QUE FRANJA DE LA PISTA ESTA CADA COLOR")
    for col, nombre in ((TRA_LEJOS, "lejano"), (TRA_CERCA, "cercano")):
        ys = [y for _, y in pos if im.load()[_, y] == col] if False else None
    p = im.load()
    for col, nombre in ((TRA_LEJOS, "lejano"), (TRA_CERCA, "cercano")):
        ys = [y for x, y in pos if p[x, y] == col]
        if ys:
            print(f"     {nombre}  {col}:  {len(ys)} px, filas de "
                  f"{min(ys)} a {max(ys)}")
    print("")

    reparto_por_fila(pos)
    mapa_visual(im)

    print("  UNA FILA CUALQUIERA, BUSCANDO PERIODO")
    buscar_periodo_horizontal(im, 140)
    buscar_periodo_horizontal(im, 145)

    print("  UNA COLUMNA, BUSCANDO PERIODO VERTICAL")
    buscar_periodo_vertical(im, 100)
    buscar_periodo_vertical(im, 120)

    buscar_por_modulo(im)


if __name__ == "__main__":
    main()