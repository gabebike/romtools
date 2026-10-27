# tabla_arranque.py - Genera la tabla (dx, dy) del paneo del ARRANQUE (intro)
# para camera.gd, leida de salida/panos.csv (panos medidos POR IMAGEN en
# m7probe).
#
# LA TABLA ES EL TRAMO 76..209 (ronda 2026-10-27, §20.9)
# ======================================================
# El usuario pidio que el intro EMPIECE ARRIBA: vista alta con los linieres
# sentados en el muro del fondo y la grada, y de ahi baje a la pista.  En el
# video del attract (youtu.be/1tFyUst5Hrc, f870..910) se ve exactamente eso:
# el intro arranca en una vista alta de la pista y baja hasta el suelo.
#
# Ese movimiento tambien esta medido en m7probe: panos.csv frames 52..140
# suben de (1,0) a (-61,+42) -el pico, frame 76, con los dos linieres y el
# juez en pantalla (t00076)- y vuelven a (-18,0) en el 140.  La tabla
# cableada en camera.gd es el tramo CONTIGUO 76..209, sin inventar nada:
#
#     76..139   bajada de la vista alta a la pista (dy 42 -> 0)
#     140..209  deslizamiento lateral dx -18 -> +1 hasta el reposo (1,0)
#
# ANTES la tabla era el barrido 1035..1219 (reposo (1,-2) -> suelo
# (-127,-159) -> recuperacion -> corte a (1,0)).  Ese barrido es real -esta
# cotejado al 100 % en los pasos 48/60/150/185 de puerta_dip.py- pero NO es
# la entrada: empieza a ras de pista y BAJA al relleno del suelo.  Es el
# barrido de match-start del ROM (los cuatro jugadores quietos, el toss
# despues del corte del 1220, §20.9).  Se sigue midiendo aqui con --saque,
# pero no se cablea: el original lo hace con un plano cercano de la pista
# (t01100) que el clon no sabe dibujar, y reproducirlo como paneo del mundo
# enseñaba el relleno gris de abajo.
#
# POR QUE VIENE DE LA IMAGEN Y NO DEL REGISTRO (§17)
# ===================================================
# El registro mode7 (pan_y = 128 - vscroll) y la imagen discrepan en la
# rampa, y hay VARIAS animaciones de camara segun el contexto (cada corrida
# del demo capta una distinta).  El criterio del proyecto es que cuando
# registro e imagen discrepan MANDA LA IMAGEN, y la imagen es ademas la unica
# fuente que tiene FRAMES para el cotejo pixel a pixel.
#
# Uso:
#   python tabla_arranque.py            -> _PANEO_ARRANQUE_* (intro, 76..209)
#   python tabla_arranque.py --saque    -> _PANEO_SAQUE_* (1035..1219)
from __future__ import annotations

import csv
import io
import sys
from pathlib import Path

PANOS = Path(__file__).resolve().parent / "salida" / "panos.csv"

SAQUE = "--saque" in sys.argv[1:]
F0, F1 = (1035, 1219) if SAQUE else (76, 209)
NOMBRE_X = "_PANEO_SAQUE_X" if SAQUE else "_PANEO_ARRANQUE_X"
NOMBRE_Y = "_PANEO_SAQUE_Y" if SAQUE else "_PANEO_ARRANQUE_Y"


def main() -> None:
    filas = {}
    with io.open(PANOS, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            filas[int(r["frame"])] = (int(r["dx"]), int(r["dy"]))
    faltan = [f for f in range(F0, F1 + 1) if f not in filas]
    if faltan:
        raise SystemExit("faltan frames en panos.csv: %s" % faltan[:10])

    pares = [filas[f] for f in range(F0, F1 + 1)]
    print("frames %d..%d = %d pasos" % (F0, F1, len(pares)))
    print("  arranca en (%d, %d) y termina en (%d, %d)" % (
        pares[0][0], pares[0][1], pares[-1][0], pares[-1][1]))
    print("  dx min %d, dx max %d, dy min %d, dy max %d" % (
        min(p[0] for p in pares), max(p[0] for p in pares),
        min(p[1] for p in pares), max(p[1] for p in pares)))
    print()
    print("  const %s := [" % NOMBRE_X)
    linea = "   "
    for dx, _ in pares:
        linea += " %d," % dx
        if len(linea) > 70:
            print(linea)
            linea = "   "
    if linea.strip():
        print(linea)
    print("  ]")
    print()
    print("  const %s := [" % NOMBRE_Y)
    linea = "   "
    for _, dy in pares:
        linea += " %d," % dy
        if len(linea) > 70:
            print(linea)
            linea = "   "
    if linea.strip():
        print(linea)
    print("  ]")


if __name__ == "__main__":
    main()
