# tabla_arranque.py - Genera la tabla (dx, dy) del paneo del ARRANQUE para
# camera.gd, leida de salida/panos.csv (panos medidos POR IMAGEN en m7probe).
#
# POR QUE VIENE DE LA IMAGEN Y NO DEL REGISTRO (§17)
# ===================================================
# El paneo fuerte no es fuente unica: hay tres mediciones del "barrido" y no
# coinciden en la rampa:
#
#   * tabla vieja de camera.gd (vscroll de arranque.txt, el fichero ORIGINAL,
#     ya sobrescrito): ~51 frames, saltos de 3 y 4, pan_y 0 -> -159.
#   * arranque.txt REGENERADO: dip 1175..1232 (58 frames) de pan +126 (banda)
#     a -159 (muro) con hscroll 255 CONSTANTE, y otro dip 2144..2210 (67 f)
#     de pan 0 a -159 con hscroll 128 -> 68 (dx +60, el espejo).
#   * m7probe por IMAGEN (panos.csv): dip 1036..1081 (46 frames), recuperacion
#     lenta hasta 1219 y CORTE a (1,0) en 1220.
#
# El juego tiene VARIAS animaciones de camara segun el contexto, y cada
# corrida del demo capta una distinta.  Lo que TODAS comparten y por tanto
# esta confirmado: los suelos dx = -127 (hscroll 255 = +127 en mode7) y
# dy = -159 (vscroll 287).  Y §17 ya fijo el criterio del proyecto: cuando
# registro e imagen discrepan, LA IMAGEN MANDA.  Ademas es la unica fuente
# que tiene FRAMES que sirven para el cotejo pixel a pixel.
#
# Asi que la tabla del clon son las parejas (dx, dy) MISMO-FRAME de
# panos.csv, frames 1035..1219: reposo (1,-2), bajada al muro (-127,-159),
# recuperacion lenta y corte.  El corte (salto a (0,0)) lo aplica camera.gd
# al terminar la tabla, igual que lo hace el ROM en el frame 1220.
from __future__ import annotations

import csv
import io
from pathlib import Path

PANOS = Path(__file__).resolve().parent / "salida" / "panos.csv"

F0, F1 = 1035, 1219        # reposo inicial .. ultimo frame antes del corte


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
    print("  arranca en (%d, %d) y frena en (%d, %d)" % (
        pares[0][0], pares[0][1], pares[-1][0], pares[-1][1]))
    print("  suelos: dx min %d, dy min %d" % (
        min(p[0] for p in pares), min(p[1] for p in pares)))
    print()
    print("  const _PANEO_ARRANQUE_X := [")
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
    print("  const _PANEO_ARRANQUE_Y := [")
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
