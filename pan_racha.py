#!/usr/bin/env python3
"""La secuencia de paneo, frame a frame, en las rachas que interesan.

Muestra como EVOLUCIONA el paneo alrededor de las veces que se mueve, para
ver si la camara arranca de golpe o con inercia, y con que umbral.

Uso:
    python pan_racha.py 1400 1440
    python pan_racha.py 880 910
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
    a = int(sys.argv[1]) if len(sys.argv) > 1 else 1395
    b = int(sys.argv[2]) if len(sys.argv) > 2 else 1445
    pan = {int(r["frame"]): r for r in leer("bandas_noche.csv")}
    fis = {int(r["frame"]): r for r in leer("fisica_original.csv")}
    cam = Camera(256, 224)
    print(f"frames {a}..{b}")
    print(" frame |    u   | pan |  pan_y |   z    | fila |   r   | nota")
    for f in range(a, b + 1):
        p = pan.get(f)
        if p is None:
            print(f" {f:5d} |   --   |  --  |   --   |")
            continue
        q = fis.get(f, {})
        u = pan_y = z = r = float("nan")
        if not math.isnan(q.get("pel_x", float("nan"))) \
                and not math.isnan(q.get("sombra_y", float("nan"))):
            u = q["pel_x"] - p["pan_x"] - 128.0
            v = q["sombra_y"] - p["pan_y"]
            if 0.0 < v < 224.0:
                z = cam.z_de_y(v)
                sem = cam.escala_x(z) * court.DOUBLES_HALF_W
                r = abs(u) / sem if sem else float("nan")
        pan_y = p["pan_y"] - (pan.get(400, {"pan_y": 0.0})["pan_y"])
        nota = "" if p["bueno"] == 1 else "NO MEDIBLE"
        print(f" {f:5d} | {u:+6.1f} | {p['pan_x'] - 1.0:+3.0f} | {pan_y:+6.1f} | "
              f"{z:6.2f} | {q.get('sombra_y', float('nan')):4.0f} | {r:5.2f} | "
              f"{nota}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
