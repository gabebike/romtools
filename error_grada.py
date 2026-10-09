"""
error_grada.py - QUE HAY EN LAS FILAS 16-63 QUE NO COINCIDE.

El cotejo del render (comparar_godot.py) reparte asi los 1.183 pixeles malos:

    filas  16- 63   ~516 px   44 %   <- ESTE SCRIPT
    filas 144-191   ~634 px   54 %   (el jugador cercano, IA de posicionamiento)
    resto           ~ 33 px    2 %

Las filas 0-15 dan el 100,0% y las 80-111 tambien, o sea que la parte de arriba
del todo y la de la red estan perfectas; lo que falla es la franja intermedia,
que es donde esta la GENTE.

La clase de error se separa sin suponer nada, con el mismo truco que
generar_figuras.py: donde el fondo del clon ya coincide pixel a pixel con el
del original, todo lo que difiere ES el objeto, y lo que no difiere es fondo.

    .  ambos iguales (fondo o figura)
    o  el ORIGINAL tiene objeto y el clon pone FONDO  -> nos falta
    u  el CLON tiene objeto y el original pone FONDO  -> sobra
    x  los dos tienen objeto y es distinto            -> mal puesto

Uso:  python error_grada.py            (filas 16-63)
      python error_grada.py 144 191    (otra franja)
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

AQUI = Path(__file__).resolve().parent
ORIG = AQUI / "orig400.png"
CLON = AQUI / "salida" / "captura_godot_256.png"

# Los tres colores de fondo de la pista noche, medidos. Todo lo que no sea
# ninguno de ellos y no sea el tramado ES un objeto (figura, linea, red...).
FONDO = {
    (49, 82, 123),     # cesped lejano / fuera
    (57, 90, 132),     # cesped cercano
    (66, 82, 99),      # tramado lejano
    (74, 90, 107),     # tramado cercano
    (148, 148, 165),   # linea lejana
    (181, 181, 198),   # linea cercana
}


def es_objeto(px: tuple[int, int, int]) -> bool:
    return px not in FONDO


def main() -> None:
    y0 = int(sys.argv[1]) if len(sys.argv) > 1 else 16
    y1 = int(sys.argv[2]) if len(sys.argv) > 2 else 63

    a = np.asarray(Image.open(ORIG).convert("RGB"))
    b = np.asarray(Image.open(CLON).convert("RGB"))
    if a.shape != b.shape:
        raise SystemExit(f"tamaños distintos: {a.shape} {b.shape}")

    sub_a, sub_b = a[y0:y1 + 1], b[y0:y1 + 1]
    iguales = np.all(sub_a == sub_b, axis=-1)

    # el mapa de clase, pero SOLO donde el fondo del clon ya coincide: para
    # decidir "objeto vs fondo" hace falta que los fondos sean los mismos
    oa = np.apply_along_axis(lambda p: es_objeto(tuple(p)), -1, sub_a)
    ob = np.apply_along_axis(lambda p: es_objeto(tuple(p)), -1, sub_b)

    clase = np.full(iguales.shape, ".", dtype="<U1")
    clase[iguales] = "."
    clase[~iguales & oa & ~ob] = "o"
    clase[~iguales & ~oa & ob] = "u"
    clase[~iguales & oa & ob] = "x"
    clase[~iguales & ~oa & ~ob] = "?"      # fondo contra fondo distinto

    h, w = iguales.shape
    malos = int((~iguales).sum())
    print(f"filas {y0}..{y1}   {h}x{w} = {h * w} px   malos {malos} "
          f"({100 * malos / (h * w):.1f} %)")
    print()
    print("  . igual   o falta (original tiene objeto)   u sobra "
          "(clon tiene objeto)   x distinto   ? fondo contra fondo")
    print()

    # cabecera de decenas, para poder leer la x
    print("      " + "".join(str((x // 10) % 10) for x in range(w)))
    for i in range(h):
        print(f"  {y0 + i:3d} " + "".join(clase[i]))

    print()
    tot = {c: int((clase == c).sum()) for c in ".oux?"}
    for c in "oux?":
        print(f"    {c}  {tot[c]:5d}")
    print()
    print(f"  LOS QUE FALTAN (o): {tot['o']} px")
    print(f"  LOS QUE SOBRAN (u): {tot['u']} px")
    print(f"  PUESTOS MAL   (x): {tot['x']} px")

    # recorte acotado de lo que falta: sirve para medirlo como hizo
    # generar_figuras.py con las figuras de los bordes.
    ys, xs = np.where(clase == "o")
    if len(ys):
        print()
        print(f"  caja de lo que falta: x{xs.min()}..{xs.max()}  "
              f"y{y0 + ys.min()}..{y0 + ys.max()}  ({len(ys)} px)")

    # Los UNICOS pixeles en los que el dibujo en si es distinto: fondo contra
    # fondo (?), o objeto contra objeto de otro color (x). Todo lo demas del
    # error es que la pelota o un jugador este en otro sitio.
    print()
    print("  pixeles de DIBUJO malo (no de posicion):")
    n = 0
    for c in "?x":
        ys, xs = np.where(clase == c)
        for y, x in zip(ys, xs):
            gy, gx = y0 + int(y), int(x)
            print(f"    {c}  x{gx:3d} y{gy:3d}   "
                  f"original {tuple(int(v) for v in a[gy, gx])}   "
                  f"clon {tuple(int(v) for v in b[gy, gx])}")
            n += 1
    if n == 0:
        print("    ninguno")


if __name__ == "__main__":
    main()
