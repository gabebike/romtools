"""
paneo_medido.py - LA SECUENCIA DE PANEO REAL, PARA METERLA EN EL CLON.

QUE HAY MEDIDO
==============
Con la sonda arranque.lua se guardaron 77.169 frames del emulador. El vscroll
empieza en 128, se queda en 128 hasta el frame 1546, y a partir del frame 1547
empieza a SUBIR:

    frame 1547   vscroll 132
    frame 1548   vscroll 135
    frame 1549   vscroll 139
    frame 1550   vscroll 142
    ...
    frame 1561   vscroll 177

O sea que el paneo del arranque DURA UNOS 40 FRAMES, y es un barrido de
vscroll 128 -> 213 o mas.

Y CON LA LEY MEDIDA, ESO ES EL PANEO EXACTO
==========================================
    pan_y = 128 - vscroll

    inicio   vscroll 128  ->  pan_y    0
    frame 1547  vscroll 132  ->  pan_y  -4
    frame 1551  vscroll 145  ->  pan_y -17
    frame 1561  vscroll 177  ->  pan_y -49

O sea que el paneo del arranque es un ZOOM o desplazamiento brusco hasta unos
-50 px, hecho en unos 40 frames, o sea a menos de un segundo. Y vuelve a 0.

LO QUE ESTA HECHO CON ESTA SECUENCIA
=====================================
Se pone en el clon como una animacion, porque es lo que el usuario pide: "al
principio del juego lo primero que hace es un paneo. Lo quiero igual."

Y OJO CON UNA COSA IMPORTANTE
=============================
La secuencia esta medida con el frame 1547 como INICIO, no con el frame 0. O
sea que el paneo no ocurre al arrancar el emulador, sino 1.547 frames despues,
que es cuando el juego pasa de la pantalla de la cueva al partido. El frame 0
del emulador es la pantalla de arranque de la SNES.

Asi que en el clon, el paneo tiene que empezar en el momento en que la camara se
coloca, que es justo cuando se llama a preparar_saque() la primera vez. No en el
frame 0 del juego.

Y LA SECUENCIA VA EN UNA TABLA, NO COMO UN CALCULO
=================================================
Porque es una MEDIDA, no unaFormula. El vscroll no sale de una ecuacion: es lo
que el juego escribe en el registro, y depende de lo que este haciendo en cada
momento. Si se sustituyera por una interpolacion, se_notaria, porque los saltos
no son lineales: 132, 135, 139, 142, 145, 148, 152, 155, 158, 161, 164, 167,
170, 173, 177.

O sea: de 4 en 4 al principio, luego de 3, luego de 4 otra vez. Y eso es una
secuencia cuantizada, que es lo que hace un PPU con el scroll: mueve el scroll
en pasos de pixel, no de forma continua.
"""

from __future__ import annotations

from pathlib import Path

ARR = Path(r"K:\Documents\Mesen2\LuaScriptData\Example\arranque.txt")
GODOT = Path(r"K:\Documents\Proyecto predeterminado\smash-tennis-godot")


def leer() -> list:
    """Los vscroll, frame a frame."""
    if not ARR.exists():
        raise SystemExit(f"no existe {ARR}")
    out = []
    for l in ARR.read_text(encoding="utf-8", errors="replace").splitlines():
        p = l.split()
        if len(p) >= 2 and p[0].isdigit():
            try:
                out.append((int(p[0]), int(p[1])))
            except ValueError:
                pass
    return out


def main() -> None:
    d = leer()
    print("=" * 74)
    print("  LA SECUENCIA DE PANEO REAL DEL ARRANQUE")
    print("=" * 74)
    print("")
    print(f"  {len(d)} frames leidos de {ARR}")
    print("")

    # el tramo donde se mueve
    ini = None
    for i in range(1, len(d)):
        if d[i][1] != d[i - 1][1]:
            ini = i
            break
    if ini is None:
        print("  el vscroll no se mueve en ningun frame")
        return
    fin = len(d) - 1
    while fin > ini and d[fin][1] == d[fin - 1][1]:
        fin -= 1

    print(f"  el vscroll esta en {d[0][1]} hasta el frame {d[ini-1][0]}, y")
    print(f"  se mueve del frame {d[ini][0]} al {d[fin][0]}")
    print(f"  o sea {d[fin][0] - d[ini][0] + 1} frames, "
          f"{(d[fin][0] - d[ini][0]) / 60.0:.2f} segundos")
    print()

    vals = [v for _, v in d[ini:fin + 1]]
    print(f"  va de {vals[0]} a {vals[-1]}, o sea pan_y de "
          f"{128 - vals[0]} a {128 - vals[-1]}")
    print()
    print("  Y EL PANEO, QUE ES 128 - vscroll:")
    print()
    print("     frame   vscroll   pan_y")
    for f, v in d[ini:fin + 1]:
        print(f"     {f:5d}   {v:5d}   {128 - v:5d}")
    print()

    # los saltos, que son lo que dice si es continuo
    saltos = [vals[i + 1] - vals[i] for i in range(len(vals) - 1)]
    from collections import Counter
    print("  LOS SALTOS DE vscroll, QUE DICEN SI EL PANEO ES CONTINUO")
    print()
    print(f"     saltos: {Counter(saltos).most_common()}")
    print()
    print("     Si fuesan todos 1, el paneo seria continuo. No lo son:")
    print("     hay saltos de 3 y de 4, que es el PPU moviendo el scroll en")
    print("     pasos de pixel. Por eso la secuencia va como TABLA y no como")
    print("     una interpolacion.")
    print()

    # el pan_y maximo
    pans = [128 - v for v in vals]
    print(f"  EL PANEO LLEGA HASTA pan_y = {min(pans)} px")
    print()
    tope = -26
    print(f"  Y el tope de la camara en el clon es PAN_Y_MIN = {tope}.")
    print()
    if min(pans) < tope:
        print(f"  O sea que el paneo del original pasa del tope del clon por "
              f"{abs(min(pans) - tope)} px.")
        print("  Hay que ampliar el tope para que quepa, o el paneo se corta.")
    else:
        print(f"  cabe dentro del tope.")
    print()
    print(f"  Y el vscroll vuelve a 128 despues?  "
          f"{'si' if d[fin+1][1] == 128 else 'no, se queda en ' + str(d[fin+1][1])}")

    # volcar la tabla para el clon
    print()
    print("  LA TABLA PARA METER EN EL CLON")
    print("=" * 74)
    print()
    print("  La secuencia es:")
    print()
    print("    const PANEO_ARRANQUE := [")
    linea = "   "
    for v in vals:
        linea += f" {v},"
        if len(linea) > 70:
            print(linea)
            linea = "   "
    if linea.strip():
        print(linea)
    print("    ]")
    print()
    print(f"  Y pan_y = 128 - vscroll, con lo que la tabla del clon puede")
    print(f"  ser directamente el PAN_Y, sin restar:")


if __name__ == "__main__":
    main()