#!/usr/bin/env python3
"""Los frames con la pelota lejos del centro, uno por uno.

La pregunta: ¿por que hay frames con la pelota a |u| > 80 px de descentramiento
y la camara QUIETA?  O el umbral no es de pantalla, o esos frames no son de
juego (pelota muerta), o la medida falla.

Se listan todos los frames con |u| > 72 px con su profundidad, su paneo y si
la pelota se esta moviendo respecto al frame anterior.

Uso:
    python pan_lista.py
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


def main() -> int:
    pan = {int(r["frame"]): r for r in leer("bandas_noche.csv")}
    fis = {int(r["frame"]): r for r in leer("fisica_original.csv")}
    cam = Camera(256, 224)

    filas = []
    for f, p in pan.items():
        if p["bueno"] != 1:
            continue
        q = fis.get(f)
        if q is None or math.isnan(q.get("pel_x", float("nan"))) \
                or math.isnan(q.get("sombra_y", float("nan"))):
            continue
        u = q["pel_x"] - p["pan_x"] - 128.0
        dx = p["pan_x"] - 1.0
        v = q["sombra_y"] - p["pan_y"]
        if not (0.0 < v < 224.0):
            continue
        z = cam.z_de_y(v)
        sem = cam.escala_x(z) * court.DOUBLES_HALF_W
        filas.append((f, u, dx, z, v, sem, q["pel_x"], q["sombra_y"]))

    sel = [t for t in filas if abs(t[1]) > 72]
    sel.sort(key=lambda t: abs(t[1]))
    print(f"frames con |u| > 72 px: {len(sel)} de {len(filas)}")
    print(" frame |    u   | pan |   z    | fila |  sem  |   r   | pelota")
    prev = {}
    for t in filas:
        prev[t[0]] = t
    for f, u, dx, z, v, sem, px, sy in sel:
        # ¿se mueve la pelota respecto al frame anterior?
        a = prev.get(f - 1)
        if a is None:
            mov = "?"
        else:
            d = abs(px - a[6]) + abs(sy - a[7])
            mov = "fija" if d < 1.5 else f"mueve {d:4.1f}"
        marca = "" if abs(dx) >= 2 else "   <-- SIN PANE"
        print(f" {f:5d} | {u:+6.1f} | {dx:+3.0f} | {z:6.2f} | {v:4.0f} | "
              f"{sem:5.1f} | {abs(u) / sem:5.2f} | {mov}{marca}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
