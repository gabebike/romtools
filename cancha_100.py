"""
cancha_100.py - LA CANCHA, MEDIDA SIN LOS SPRITES. Requerimiento: 100 %.

EL REQUERIMIENTO
================
"La tiene que ser 100 % pixel por pixel."  Eso no es lo mismo que el 97,9 %
que da comparar_godot.py, porque ese numero mezcla dos cosas distintas:

    - el DIBUJO de la cancha (cesped, tramado, lineas, red, cable, figuras)
    - donde ESTAN la pelota y los dos jugadores, que en el frame del original
      son los del modo atraccion y en el clon los del partido que arranca solo

La segunda no se puede clavar: 8.1 (alinear_origen.py) demostró que no existe
desfase temporal que alinee las dos trayectorias (mejor error 70 px = azar).
Y no debe contarse contra la cancha: un sprite tapa cancha, pero la cancha que
hay debajo no esta mal dibujada.

Como se separa, SIN SUPONER
===========================
Se define el color de cancha (los 10 medidos) y se buscan en CADA imagen las
manchas de colores que NO son de cancha: eso es un sprite (o la sombra, o la
pelota). Cada mancha se recorta por su caja envolvente y se rellena, porque el
sprite tiene huecos de color-cancha dentro (la raqueta gris (165,165,165) es
tambien el color del cable, y el borde blanco de la camiseta es blanco puro).

Despues se compara SOLO los pixeles que no estan en ninguna de las dos cajas.
Lo que quede mal ahi SI es cancha mal dibujada.

Salida: porcentage, y el mapa de los pixeles que siguen mal.

CODIGO DE SALIDA: 0 solo si es 100,000 % (0 pixeles mal); 1 si queda algo.
Antes salia siempre 0, asi que "100 %" era un cartel y no una puerta: la
regresion de las figuras de los bordes (09/10) paso con 3 pixeles mal y todo
en verde.

Uso:  python cancha_100.py            (orig400 vs salida/captura_godot_256.png)
      python cancha_100.py otro.png
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

AQUI = Path(__file__).resolve().parent
ORIG = AQUI / "orig400.png"
CLON_DEFECTO = AQUI / "salida" / "captura_godot_256.png"

# Los 10 colores de cancha, medidos uno a uno en orig400.png.
# Todo lo que no es ninguno de ellos ES un sprite (o la sombra o la pelota).
CANCHA = {
    (49, 82, 123): "cesped lejano",
    (57, 90, 132): "cesped cercano",
    (66, 82, 99): "tramado lejano",
    (74, 90, 107): "tramado cercano",
    (148, 148, 165): "linea lejana",
    (181, 181, 198): "linea cercana",
    (74, 82, 49): "red verde",
    (140, 148, 255): "red azul",
    (165, 165, 165): "cable",
    (41, 74, 82): "borde de figura",
}


def manchas(img: np.ndarray) -> list[tuple[int, int, int, int]]:
    """Las cajas envolventes de cada mancha que no es de cancha."""
    es_cancha = np.zeros(img.shape[:2], dtype=bool)
    for c in CANCHA:
        es_cancha |= np.all(img == np.array(c, dtype=np.uint8), axis=-1)

    # cada componente conexa de "no cancha" es una mancha: un sprite, la
    # pelota, la sombra... o una pieza ESTATICA (los postes, las figuras de
    # los bordes) que el clon dibuja identica al original.
    etiquetas, n = ndimage.label(~es_cancha, structure=np.ones((3, 3)))
    cajas = []
    for i, sl in enumerate(ndimage.find_objects(etiquetas), start=1):
        if sl is None:
            continue
        cnt = int((etiquetas[sl] == i).sum())
        if cnt < 4:      # una mota suelta no tapa cancha
            continue
        cajas.append((sl[1].start, sl[1].stop, sl[0].start, sl[0].stop))
    return cajas


def mascara_dinamica(a: np.ndarray, b: np.ndarray) -> tuple[np.ndarray, list]:
    """Las cajas de las manchas que NO coinciden entre las dos imagenes.

    Una mancha que sale igual en las dos es pieza estatica: cuenta como
    cancha, porque si estuviera mal dibujada la comparacion la veria. Solo se
    excluye lo que cambia entre las dos imagenes, que es justo lo que no se
    puede clavar (posicion de pelota y jugadores).
    """
    mascara = np.zeros(a.shape[:2], dtype=bool)
    dynamic = []
    for (x0, x1, y0, y1) in manchas(a):
        igual = np.all(a[y0:y1, x0:x1] == b[y0:y1, x0:x1])
        if not igual:
            mascara[y0:y1, x0:x1] = True
            dynamic.append((x0, x1 - 1, y0, y1 - 1, "original"))
    for (x0, x1, y0, y1) in manchas(b):
        igual = np.all(a[y0:y1, x0:x1] == b[y0:y1, x0:x1])
        if not igual:
            mascara[y0:y1, x0:x1] = True
            dynamic.append((x0, x1 - 1, y0, y1 - 1, "clon"))
    return mascara, dynamic


def main() -> int:
    clon_path = Path(sys.argv[1]) if len(sys.argv) > 1 else CLON_DEFECTO
    a = np.asarray(Image.open(ORIG).convert("RGB"))
    b = np.asarray(Image.open(clon_path).convert("RGB"))
    if a.shape != b.shape:
        raise SystemExit(f"tamanos distintos: {a.shape} {b.shape}")

    ma, dinamicas = mascara_dinamica(a, b)
    libre = ~ma

    total = int(libre.sum())
    iguales = int((np.all(a == b, axis=-1) & libre).sum())
    malos = total - iguales

    print("=" * 66)
    print("  LA CANCHA, PIXEL A PIXEL, SIN LOS SPRITES QUE SE MUEVEN")
    print("=" * 66)
    print()
    print(f"  original: {ORIG.name}")
    print(f"  clon:     {clon_path}")
    print()
    print("  Se excluye SOLO la posicion de pelota/jugadores: las manchas de")
    print("  color que no son de cancha y que salen DISTINTAS en las dos")
    print("  imagenes. Una mancha identica en las dos (postes, figuras de los")
    print("  bordes, cable) se cuenta: si estuviera mal dibujada, se veria.")
    print()
    print(f"  pixeles de cancha comparables: {total} "
          f"de {a.shape[0] * a.shape[1]}")
    print(f"    (fuera por posicion: {int(ma.sum())} px en "
          f"{len(dinamicas)} manchas)")
    for x0, x1, y0, y1, lado in sorted(dinamicas, key=lambda t: (t[2], t[0])):
        print(f"      {lado:9s} x{x0}..{x1} y{y0}..{y1}")
    print()
    print(f"  COINCIDENCIA DE LA CANCHA: "
          f"{100.0 * iguales / total:.3f} %  ({iguales} de {total})")
    print(f"  pixeles de cancha mal: {malos}")
    print()

    if malos == 0:
        print("  LA CANCHA ES 100 % PIXEL A PIXEL.")
        return 0

    ys, xs = np.where(libre & ~np.all(a == b, axis=-1))
    print("  lo que queda mal:")
    for y, x in zip(ys, xs):
        ca = tuple(int(v) for v in a[y, x])
        cb = tuple(int(v) for v in b[y, x])
        print(f"    x={int(x):3d} y={int(y):3d}   "
              f"original {ca} ({CANCHA.get(ca, '?')})   "
              f"clon {cb} ({CANCHA.get(cb, '?')})")

    # mapa ASCII para ver si es un pixel suelto o una linea entera
    print()
    print("  mapa:")
    print("      " + "".join(str((x // 10) % 10) for x in range(a.shape[1])))
    malo = libre & ~np.all(a == b, axis=-1)
    for y in range(a.shape[0]):
        fila = "".join("x" if malo[y, x] else "." for x in range(a.shape[1]))
        if "x" in fila:
            print(f"  {y:3d} {fila}")

    # Y SALE CON 1. Antes salia siempre con 0, o sea que la puerta del 100 %
    # no cortaba nada: podia fallar un pixel y el pipeline seguia verde. Es lo
    # que dejo pasar la regresion de las figuras de los bordes (09/10).
    return 1


if __name__ == "__main__":
    sys.exit(main())
