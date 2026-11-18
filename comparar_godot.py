"""
comparar_godot.py - Cotejar la captura de GODOT contra el frame del ORIGINAL.

Es la misma idea que romtools/comparar2.py, pero contra la captura que produce el
proyecto de Godot y no contra el clon de pygame. Sirve para responder a una
pregunta concreta: cuando se Migra el render a otro motor, sigue salir la pista
igual?

NO ES UNA COMPARACION DE JUEGO. El frame del original es del modo atraccion con
los jugadores en otras posiciones, asi que los sprites NO se pueden comparar. Lo
que se mide es el CESPIED y las LINEAS, que es lo que se calibro pixel a pixel:

    - coincidencia exacta, pixel a pixel, de toda la imagen
    - lo mismo excluyendo el tramado, que sigue sin estar implementado

Que dos imagenes que puntuen parecido NO significa que esten bien: dos imagenes
distintas puntúan parecido si el original tiene mucho cesped de un solo color. Lo
que separa un acierto de una casualidad es que ademas el error se concentrate
donde tiene que concentrarse. Por eso se imprime tambien la fila peor.

USO:
    python comparar_godot.py <captura.png> [origen.png] [--filas=y0:y1]

El origen por defecto es orig400.png (frame 400 del original).  Con
origen.png se coteja contra CUALQUIER frame de 256x224 (p. ej. los de
m7probe, para la puerta del arranque).  --filas restringe la metrica a
una ventana de filas: sirve para medir solo el muro, que es la zona que
NO lleva sprites ni HUD y por eso se puede cotejar exacta.
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

ORIG = Path(r"R:\Documents\Proyecto predeterminado\romtools\orig400.png")

# Los colores medidos del cesped del original. Son la referencia, no el objetivo:
# si el clon pone uno de estos y coincide, es que lo ha clavado.
CESPED_LEJOS = (49, 82, 123)
CESPED_CERCA = (57, 90, 132)


def cargar(p: Path) -> Image.Image:
    im = Image.open(p).convert("RGB")
    if im.size != (256, 224):
        raise SystemExit(f"{p} es {im.size}, y tiene que ser 256x224")
    return im


def comparar(a: Image.Image, b: Image.Image,
             filas: tuple[int, int] | None = None) -> None:
    pa = a.load()
    pb = b.load()

    y0, y1 = filas if filas is not None else (0, 224)
    total = 256 * (y1 - y0)
    iguales = 0
    # el tramado del original son pixeles que no son ni cesped claro ni oscuro
    # ni linea. Si los excluimos, la comparacion es "de lo que depende de la
    # geometria y los colores, sin el tramado".
    sin_tramado = 0
    iguales_sin_tramado = 0

    filas_iguales = [0] * 224

    for y in range(y0, y1):
        for x in range(256):
            ca = pa[x, y]
            cb = pb[x, y]
            ok = ca == cb
            if ok:
                iguales += 1
                filas_iguales[y] += 1
            # el tramado: colores "raros", es decir que no son los tres de la
            # pista ni las lineas
            raro = (
                ca not in (CESPED_LEJOS, CESPED_CERCA)
                and not (ca[0] > 130 and ca[1] > 130 and ca[2] > 130)
                and ca != (0, 0, 0)
            )
            if not raro:
                sin_tramado += 1
                if ok:
                    iguales_sin_tramado += 1

    print(f"  resolucion: 256x224, filas {y0}..{y1 - 1}, "
          f"{total} pixeles")
    print("")
    print(f"  coincidencia exacta, pixel a pixel: "
          f"{100.0 * iguales / total:.1f}%  ({iguales} de {total})")
    print(f"  sin contar el tramado del original: "
          f"{100.0 * iguales_sin_tramado / max(1, sin_tramado):.1f}%  "
          f"({iguales_sin_tramado} de {sin_tramado})")
    print("")

    print("  por franjas de 16 filas, para ver DONDE esta el error:")
    print("")
    print("     filas       clon")
    # sumas acumuladas: antes se Restaba filas_court[y0-1], y con y0=0 eso es
    # la ultima fila, con lo que la primera franja salia de 57.000 px de mas.
    acum = [0] * 225
    for i in range(224):
        acum[i + 1] = acum[i] + filas_iguales[i]
    for y0b in range(y0, y1, 16):
        y1b = min(y1, y0b + 16)
        m = acum[y1b] - acum[y0b]
        n = 256 * (y1b - y0b)
        pct = 100.0 * m / n
        barra = "#" * int(round(pct / 100.0 * 40.0))
        print(f"     {y0b:3d}-{y1b - 1:3d}   {pct:5.1f}%  {barra}")
    print("")

    peor = min(range(y0, y1), key=lambda y: filas_iguales[y])
    mejor = max(range(y0, y1), key=lambda y: filas_iguales[y])
    print(f"  la fila que peor coincide: y={peor}  "
          f"({100.0 * filas_iguales[peor] / 256:.1f}%)")
    print(f"  la fila que mejor coincide: y={mejor}  "
          f"({100.0 * filas_iguales[mejor] / 256:.1f}%)")
    print("")
    print(f"  los colores que pone el clon en la fila {peor}:")
    fila = [pb[x, peor] for x in range(0, 256, 32)]
    print("    x=0,32,64,...224 -> " + "  ".join(str(c) for c in fila))
    print(f"  y los que tiene el original:")
    fila = [pa[x, peor] for x in range(0, 256, 32)]
    print("    x=0,32,64,...224 -> " + "  ".join(str(c) for c in fila))


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    filas: tuple[int, int] | None = None
    for a in sys.argv[1:]:
        if a.startswith("--filas="):
            ry = a[8:].split(":")
            filas = (int(ry[0]), int(ry[1]))
    if not args:
        raise SystemExit("uso: python comparar_godot.py <captura.png> "
                         "[origen.png] [--filas=y0:y1]")
    cap = Path(args[0])
    if not cap.is_file():
        raise SystemExit(f"no existe {cap}")
    orig = Path(args[1]) if len(args) > 1 else ORIG
    if not orig.is_file():
        raise SystemExit(f"no existe {orig}")
    print("=" * 66)
    print("  COTEJO DEL RENDER DE GODOT CONTRA EL FRAME DEL ORIGINAL")
    print("=" * 66)
    print("")
    print(f"  original: {orig}")
    print(f"  clon:     {cap}")
    print("")
    comparar(cargar(orig), cargar(cap), filas)


if __name__ == "__main__":
    main()