#!/usr/bin/env python3
"""¿En que umbral dispara el paneo horizontal?

`pan_ajuste.py` no acaba de cerrar el horizontal porque la mayoria de los
frames estan en el neutro, y cualquier modelo con ganancia baja se lleva el
premio.  Aqui se mira la cosa de frente: se ordena por el DESCENTRAMIENTO de
la pelota y se ve en que frames la camara se ha movido de verdad.

Se miran las dos variables candidatas:

  u   = pelota sin paneo, respecto al centro, en PX DE PANTALLA
  r   = lo mismo, en SEMIANCHOS DE PISTA a la profundidad de la pelota

Si la camara dispara siempre al mismo r y no al mismo u, el umbral esta en
funcion de la profundidad y no de la pantalla.

Uso:
    python pan_umbral.py
"""

from __future__ import annotations

import csv
import math
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(BASE, "salida")
sys.path.insert(0, os.path.join(BASE, "..", "smash-tennis-py"))

from src.render.camera import Camera          # noqa: E402
from src.sim import court                     # noqa: E402


def leer(nombre: str) -> list[dict[str, float]]:
    out = []
    with open(os.path.join(SALIDA, nombre), encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            d = {}
            for k, v in r.items():
                try:
                    d[k] = float(v)
                except (TypeError, ValueError):
                    d[k] = float("nan")
            out.append(d)
    return out


def tabla(pares: list[tuple[float, float]], etiqueta: str,
          cortes: list[float]) -> None:
    print(f"\n  {etiqueta}")
    print(f"    {'rango':>16} | {'n':>4} | {'con paneo':>9} | "
          f"{'pan |med|':>9} {'max|pan|':>8}")
    for a, b in zip(cortes, cortes[1:]):
        sel = [p for p in pares if a <= p[0] < b]
        if not sel:
            continue
        mov = [abs(p[1]) for p in sel if abs(p[1]) >= 2]
        absd = sorted(abs(p[1]) for p in sel)
        print(f"    {a:+8.2f}..{b:+8.2f} | {len(sel):4d} | "
              f"{len(mov):9d} | {absd[len(absd) // 2]:9.1f} {absd[-1]:8.1f}")


def main() -> int:
    pan = {int(r["frame"]): r for r in leer("bandas_noche.csv")}
    fis = {int(r["frame"]): r for r in leer("fisica_original.csv")}
    cam = Camera(256, 224)

    pares = []
    for f, p in pan.items():
        if p["bueno"] != 1:
            continue
        q = fis.get(f)
        if q is None or math.isnan(q.get("pel_x", float("nan"))):
            continue
        if math.isnan(q.get("sombra_y", float("nan"))):
            continue
        u = q["pel_x"] - p["pan_x"] - 128.0
        dx = p["pan_x"] - 1.0              # neutro medido = +1
        v = q["sombra_y"] - p["pan_y"]
        if not (0.0 < v < 224.0):
            continue
        z = cam.z_de_y(v)
        sem = cam.escala_x(z) * court.DOUBLES_HALF_W
        if sem <= 1:
            continue
        pares.append((u, dx, z, sem, u / sem, v))
    print(f"pares: {len(pares)}")

    tabla([(abs(u), dx) for u, dx, *_ in pares],
          "u: descentramiento en PX DE PANTALLA",
          [0, 20, 40, 55, 65, 72, 80, 88, 96, 104, 112, 125, 150, 200])

    tabla([(abs(u) / sem, dx) for u, dx, z, sem, _r, _v in pares],
          "r: en SEMIANCHOS DE PISTA (profundidad de la pelota)",
          [0.0, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.4, 1.7, 2.2])

    # ¿depende de la profundidad?  dentro de la misma franja de u
    print("\n  dentro de cada franja de |u|, ¿el paneo va con la profundidad?")
    for a, b in ((65, 80), (80, 95), (95, 130)):
        sel = [(z, dx, u) for u, dx, z, _s, _r, _v in pares
               if a <= abs(u) < b]
        if not sel:
            continue
        con = [t for t in sel if abs(t[1]) >= 2]
        sin = [t for t in sel if abs(t[1]) < 2]
        print(f"    |u| {a}..{b}: n={len(sel)}  con paneo={len(con)}  "
              f"s paneo={len(sin)}")
        if con:
            print(f"        z con paneo    : "
                  f"{min(t[0] for t in con):6.2f}..{max(t[0] for t in con):6.2f}"
                  f"   med={sorted(t[0] for t in con)[len(con) // 2]:6.2f}")
        if sin:
            print(f"        z sin paneo    : "
                  f"{min(t[0] for t in sin):6.2f}..{max(t[0] for t in sin):6.2f}"
                  f"   med={sorted(t[0] for t in sin)[len(sin) // 2]:6.2f}")

    # la tabla de pan contra la SOMBRA, que es la profundidad, sin mas
    tabla([(v, dx) for _u, dx, _z, _s, _r, v in pares],
          "fila de la sombra SIN paneo (profundidad, px)",
          [40, 80, 120, 150, 170, 185, 195, 205, 215, 230])

    # ¿hay frames con la pelota fuera de pantalla y sin paneo?
    raros = [(u, dx, z) for u, dx, z, _s, _r, _v in pares if abs(dx) < 2 and abs(u) > 95]
    print(f"\n  frames con |u| > 95 y SIN paneo: {len(raros)}")
    for t in sorted(raros, key=lambda t: -abs(t[0]))[:12]:
        print(f"    u={t[0]:+7.1f}  pan={t[1]:+.0f}  z={t[2]:6.2f}")
    con = [(u, dx, z) for u, dx, z, _s, _r, _v in pares if abs(dx) >= 2]
    print(f"  frames CON paneo: {len(con)}")
    for t in sorted(con, key=lambda t: -abs(t[1]))[:12]:
        print(f"    u={t[0]:+7.1f}  pan={t[1]:+.0f}  z={t[2]:6.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
