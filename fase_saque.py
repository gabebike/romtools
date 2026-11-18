#!/usr/bin/env python3
# fase_saque.py - las VENTANAS del ciclo de saque en el ROM, con precision fina.
#
# El diff medio redondeado a 2 decimales esconde el toss (el movimiento de
# la pelota cambia ~0.02-0.10 de media).  Aqui se recalcula a 4 decimales y
# se localiza EN QUE REGION cae cada cambio, para separar:
#   * el overlay del marcador (region superior izq, filas 0..30 col 0..100)
#   * el saque/toss (el resto de la pantalla)
# ademas se miden las ventanas MUERTAS (d < 0.02) de todo el capture, que
# son la referencia del "cuanto espera el original antes de sacar".
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

M7 = Path(r"R:\Documents\Mesen2\LuaScriptData\m7probe")
N0, N1 = 1000, 2400
# region del overlay: el texto del marcador mide ~ col 12..100, filas 7..27
OV = (slice(0, 32), slice(0, 110))


def cargar(n: int) -> np.ndarray:
    return np.asarray(Image.open(M7 / ("t%05d.png" % n)).convert("RGB"), dtype=np.int16)


def main() -> None:
    prev = cargar(N0)
    filas = []
    for n in range(N0 + 1, N1 + 1):
        f = cargar(n)
        dif = np.abs(f - prev)
        total = float(dif.mean())
        ov = float(dif[OV].mean())
        filas.append((n, total, ov))
        prev = f

    # 1) localizar el cambio grande de la zona 1258..1280
    print("== cambio en t1264..t1276 (total / region overlay) ==")
    for (n, t, o) in filas:
        if 1264 <= n <= 1276:
            print("  t%05d  total %.4f  overlay %.4f  %s" %
                  (n, t, o, "<-- overlay" if o > t * 0.5 else ""))

    # 2) ventanas muertas (d < 0.02) de toda la serie
    print("\n== ventanas MUERTAS (total < 0.020, >= 10 frames) ==")
    run = None
    for i, (n, t, o) in enumerate(filas):
        if t < 0.020:
            if run is None:
                run = [n, n]
            else:
                run[1] = n
        else:
            if run is not None and run[1] - run[0] + 1 >= 10:
                print("  t%05d..t%05d  (%d frames)" % (run[0], run[1], run[1] - run[0] + 1))
            run = None
    if run is not None and run[1] - run[0] + 1 >= 10:
        print("  t%05d..t%05d  (%d frames)" % (run[0], run[1], run[1] - run[0] + 1))

    # 3) arranques de actividad tras cada ventana muerta: el primer frame
    #    con total >= 0.10 (el saque arranca de golpe: el servidor mueve
    #    el brazo y la pelota sube)
    print("\n== arranques de actividad (>= 0.10) tras quietud ==")
    quieto = True
    for (n, t, o) in filas:
        if t < 0.020:
            quieto = True
        elif quieto and t >= 0.10:
            print("  arranca t%05d  (total %.4f, overlay %.4f)" % (n, t, o))
            quieto = False


if __name__ == "__main__":
    main()
