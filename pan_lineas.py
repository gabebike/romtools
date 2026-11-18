#!/usr/bin/env python3
"""El paneo vertical MEDIDO EN LAS DOS LINEAS DE FONDO, por separado.

`fisica_original.py` mide el vertical con `fila_fondo`, que coge dos lineas
horizontales estaticas y devuelve una sola cifra.  Aqui se miden las DOS por
separablemente, buscando el desplazamiento que minimiza la diferencia contra
el frame de referencia:

    linea lejana   filas  44..52
    linea cercana  filas 198..206

Si las dos dan lo mismo, el paneo es una traslacion y la medida es buena.
Si no, una de las dos se esta pegando a otra cosa (un jugador, la red, el
publico).

Se cruzan ademas las dos medidas con las de `fisica_original.csv`, para
saber cual de las tres es la que se equivoca.

Uso:
    python pan_lineas.py [frame_de_referencia]
"""

from __future__ import annotations

import csv
import math
import os
import sys

import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(BASE, "salida")
M7 = r"R:\Documents\Mesen2\LuaScriptData\m7probe"

BANDAS = {"lejana": (44, 53, 40, 216), "cercana": (198, 207, 40, 216)}
BUSCA = 40


def grises(path: str) -> np.ndarray:
    return np.asarray(Image.open(path).convert("L")).astype(np.float64)


def desplazamiento_y(a: np.ndarray, b: np.ndarray,
                     banda: tuple[int, int, int, int]) -> tuple[int, float]:
    """Mejor dy tal que b[y+dy] casa con a[y] en la banda. Devuelve (dy, sobra)."""
    y0, y1, x0, x1 = banda
    ref = a[y0:y1, x0:x1]
    mejor = None
    for d in range(-BUSCA, BUSCA + 1):
        yy0, yy1 = y0 + d, y1 + d
        if yy0 < 0 or yy1 > b.shape[0]:
            continue
        dif = float(np.abs(ref - b[yy0:yy1, x0:x1]).mean())
        if mejor is None or dif < mejor[0]:
            mejor = (dif, d)
    assert mejor is not None
    # sobra: diferencia en el mejor punto contra la diferencia tipica al
    # desplazarse uno mas, para saber si el minimo es nítido
    return mejor[1], mejor[0]


def leer_rasgos() -> dict[int, tuple[float, float]]:
    out = {}
    with open(os.path.join(SALIDA, "fisica_original.csv"),
              encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            try:
                f = int(float(r["frame"]))
                x = float(r["pan_x"])
                y = float(r["pan_y"])
            except (KeyError, TypeError, ValueError):
                continue
            if math.isnan(x) or math.isnan(y):
                continue
            out[f] = (x, y)
    return out


def main() -> int:
    ref_n = int(sys.argv[1]) if len(sys.argv) > 1 else 400
    nom = sorted((f for f in os.listdir(M7) if f.startswith("t")
                  and f.endswith(".png") and f[1:-4].isdigit()))
    frames = [int(f[1:-4]) for f in nom]
    ref_path = os.path.join(M7, f"t{ref_n:05d}.png")
    if not os.path.exists(ref_path):
        print(f"no existe {ref_path}")
        return 1
    ref = grises(ref_path)
    print(f"referencia: t{ref_n:05d}.png")
    rasgos = leer_rasgos()

    filas = []
    for f, n in zip(frames, nom):
        img = grises(os.path.join(M7, n))
        dy, e1 = desplazamiento_y(ref, img, BANDAS["lejana"])
        dc, e2 = desplazamiento_y(ref, img, BANDAS["cercana"])
        filas.append((f, dy, e1, dc, e2))

    # --- resumen ------------------------------------------------------- #
    print(f"frames: {len(filas)}")
    iguales = sum(1 for _f, a, _e, b, _e2 in filas if a == b)
    print(f"las dos lineas dan el mismo dy en {iguales}/{len(filas)}")

    def resumen(v: list[int], nombre: str) -> None:
        s = sorted(v)
        print(f"  {nombre}: min={s[0]:+4d} p1={s[int(len(s)*0.01)]:+4d} "
              f"med={s[len(s)//2]:+4d} p99={s[int(len(s)*0.99)]:+4d} "
              f"max={s[-1]:+4d}")

    resumen([a for _f, a, _e, _b, _e2 in filas], "dy linea lejana")
    resumen([b for _f, _a, _e, b, _e2 in filas], "dy linea cercana")

    # --- contra los rasgos -------------------------------------------- #
    if ref_n in rasgos:
        print(f"\ncontra fisica_original.csv (frame {ref_n}: "
              f"pan = {rasgos[ref_n]}):")
        ex, ec, dif = [], [], []
        ry = rasgos[ref_n][1]
        for f, a, _e, b, _e2 in filas:
            if f not in rasgos:
                continue
            ex.append(a - (rasgos[f][1] - ry))
            ec.append(b - (rasgos[f][1] - ry))
            dif.append(a - b)
        for nombre, v in (("lejana - rasgos", ex), ("cercana - rasgos", ec),
                          ("lejana - cercana", dif)):
            cero = sum(1 for z in v if z == 0)
            print(f"  {nombre:22s} ==0: {cero:4d}/{len(v)}   "
                  f"max|d|={max(abs(z) for z in v)}")

    # --- desacuerdos --------------------------------------------------- #
    mal = [(f, a, b, rasgos.get(f, (None, None))[1])
           for f, a, _e, b, _e2 in filas if a != b]
    print(f"\ndesacuerdos entre las dos lineas: {len(mal)}")
    for t in mal[:25]:
        f, a, b, r = t
        print(f"  frame {f:5d}  lejana={a:+4d}  cercana={b:+4d}  "
              f"rasgo={('%.2f' % r) if r is not None else '  nan'}")

    out = os.path.join(SALIDA, "paneo_lineas.csv")
    with open(out, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["frame", "dy_lejana", "dy_cercana", "e_lejana", "e_cercana"])
        for f, a, e1, b, e2 in filas:
            w.writerow([f, a, b, round(e1, 3), round(e2, 3)])
    print(f"\nsalida: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
