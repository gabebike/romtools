#!/usr/bin/env python3
"""La REGLA del paneo: que hace que la camara se mueva, y donde frena.

Cruza tres cosas medidas sobre los MISMOS frames de la pista noche:

  * el paneo, medido por bandas (`pan_banda.py` -> `bandas_noche.csv`),
  * la pelota y su sombra, medidos por `fisica_original.py`
    (`fisica_original.csv`),
  * la pista de referencia (frame 400, paneo 0).

Con eso se responde a las dos preguntas que hay que contestar antes de
tocar la camara del clon:

  * ¿con QUE umbral arranca?  (nuestro clon usa X_BORDE y Z_BORDE)
  * ¿donde FRENNA?            (los topes, que son los limites)

Uso:
    python pan_regla.py
"""

from __future__ import annotations

import csv
import math
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(BASE, "salida")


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


def tabla(pares: list[tuple[float, float]], cortes: list[float],
          etiqueta: str) -> None:
    print(f"  {etiqueta}")
    print(f"    {'rango':>18} | {'n':>4} | pan med      min      max")
    for a, b in zip(cortes, cortes[1:]):
        sel = sorted(p[1] for p in pares if a <= p[0] < b)
        if not sel:
            continue
        print(f"    {a:+8.1f}..{b:+8.1f} | {len(sel):4d} | "
              f"{sel[len(sel)//2]:+8.2f} {sel[0]:+8.2f} {sel[-1]:+8.2f}")


def main() -> int:
    pan = {int(r["frame"]): r for r in leer("bandas_noche.csv")}
    fis = {int(r["frame"]): r for r in leer("fisica_original.csv")}
    print(f"bandas: {len(pan)}   fisica: {len(fis)}")

    # frame 400 = paneo 0 en las dos mediciones
    ref = pan.get(400)
    px0 = ref["pan_x"] if ref else 0.0
    py0 = ref["pan_y"] if ref else 0.0

    pares_x, pares_y = [], []
    for f, p in pan.items():
        if not p.get("bueno") or p["bueno"] != 1:
            continue
        q = fis.get(f)
        if q is None:
            continue
        dx = p["pan_x"] - px0
        dy = p["pan_y"] - py0
        if not math.isnan(q.get("pel_x", float("nan"))):
            u = q["pel_x"] - p["pan_x"]      # pelota SIN paneo
            pares_x.append((u - 128.0, dx))
        if not math.isnan(q.get("sombra_y", float("nan"))):
            v = q["sombra_y"] - p["pan_y"]   # sombra SIN paneo
            pares_y.append((v, dy))
    print(f"pares x: {len(pares_x)}   pares y: {len(pares_y)}")

    print("\n=== HORIZONTAL: pan_x contra la x de la pelota SIN paneo ===")
    tabla(pares_x, [-160, -130, -110, -95, -85, -75, -65, -55, -40, -20,
                    0, 20, 40, 55, 65, 75, 85, 95, 110, 130, 160],
          "x de la pelota relativa al centro (px de pantalla)")

    print("\n=== VERTICAL: pan_y contra la fila de la sombra SIN paneo ===")
    tabla(pares_y, [30, 60, 90, 110, 130, 150, 165, 175, 185, 195, 205,
                    215, 230, 260],
          "fila de la sombra (mas baja = mas cerca de la linea de fondo)")

    # --- cuantas veces esta en el tope --------------------------------- #
    print("\n=== ESTA EN EL TOPE? ===")
    for nombre, vals, tope in (
            ("x", [p[1] for p in pares_x], 12.0),
            ("y", [p[1] for p in pares_y], -31.0)):
        n = len(vals)
        if not n:
            continue
        arriba = sum(1 for v in vals if v >= tope - 0.01)
        abajo = sum(1 for v in vals if v <= -tope + 0.01)
        print(f"  {nombre}: n={n}   en {tope:+.0f}: {arriba} "
              f"({100.0*arriba/n:.1f} %)   en {-tope:+.0f}: {abajo} "
              f"({100.0*abajo/n:.1f} %)")

    # --- racha temporal -------------------------------------------------- #
    print("\n=== VELOCIDAD DEL PANE (px por frame) ===")
    seq = [(f, pan[f]["pan_x"] - px0, pan[f]["pan_y"] - py0)
           for f in sorted(pan) if pan[f].get("bueno") == 1]
    vy, vx = [], []
    for a, b in zip(seq, seq[1:]):
        if b[0] - a[0] != 1:
            continue
        vx.append(abs(b[1] - a[1]))
        vy.append(abs(b[2] - a[2]))
    for nombre, v in (("dx", vx), ("dy", vy)):
        s = sorted(v)
        cero = sum(1 for z in v if z == 0)
        print(f"  {nombre}: {cero}/{len(v)} frames sin moverse; "
              f"max={s[-1]:.0f}  p99={s[int(len(s)*0.99)]:.0f}  "
              f"med={s[len(s)//2]:.0f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
