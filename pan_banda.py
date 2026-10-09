#!/usr/bin/env python3
"""EL PANE MEDIDO FRAME A FRAME, con las dos lineas de fondo a la vez.

Por que no valia lo anterior:

  * `bordes_laterales` / `fila_fondo` (fisica_original.py) miden bien, pero
    cada una por su cuenta, y `fila_fondo` se puede pegar a la linea equivocada.
  * La correlacion de fase sobre la pista entera se despeina porque la pista
    tiene lineas horizontales cada 32 y cada 44 px: hay picos falsos a +32,
    +44, +56... que son alias, no paneo.

La clave aqui es medir las DOS lineas de fondo a la vez:

    lejana  filas  44..52     (alias a +32, +56, +60...)
    cercana filas 198..206    (alias a +44)

Un desplazamiento que aliasa en una NO aliasa en la otra, asi que la suma de
los dos costes solo tiene un minimo bueno.  Lo mismo con el horizontal, con
los dos laterales de la pista (x~22 y x~232) y con el centro (x~128), que
aliasarian a +/-210.

Sale (dx, dy) entero por frame contra el frame de referencia, con un coste
residual para saber que frames se pueden medir y cuales no (fotogramas de
transicion, donde no hay pista).

Uso:
    python pan_banda.py                 # la pista noche
    python pan_banda.py dura            # la dura
    python pan_banda.py noche 400       # con otro frame de referencia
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
M7 = r"K:\Documents\Mesen2\LuaScriptData\m7probe"
CAP = r"K:\Documents\Mesen2\LuaScriptData\captura"

BUSCA = 44
# bandas horizontales (y0, y1, x0, x1) y verticales (y0, y1, x0, x1)
HOR = [(44, 53, 30, 226), (198, 207, 30, 226)]
VER = [(60, 180, 12, 34), (60, 180, 222, 244), (60, 180, 118, 138)]


def grises(path: str) -> np.ndarray:
    return np.asarray(Image.open(path).convert("L")).astype(np.float64)


def recortar(a: np.ndarray, b: np.ndarray, y0: int, y1: int, x0: int, x1: int,
             dy: int, dx: int) -> tuple[np.ndarray, np.ndarray] | None:
    """a[y0:y1, x0:x1] contra b desplazada (dy, dx). None si se sale."""
    ay0, ay1 = y0 + dy, y1 + dy
    ax0, ax1 = x0 + dx, x1 + dx
    if ay0 < 0 or ay1 > b.shape[0] or ax0 < 0 or ax1 > b.shape[1]:
        return None
    return a[y0:y1, x0:x1], b[ay0:ay1, ax0:ax1]


def medir(ref: np.ndarray, img: np.ndarray) -> tuple[int, int, float, float]:
    """(dx, dy, coste_y, coste_x) de img contra ref."""
    # --- vertical: las dos lineas a la vez ---------------------------- #
    mejor_y, coste_y = 0, float("inf")
    for d in range(-BUSCA, BUSCA + 1):
        c = 0.0
        ok = True
        for y0, y1, x0, x1 in HOR:
            p = recortar(ref, img, y0, y1, x0, x1, d, 0)
            if p is None:
                ok = False
                break
            c += float(np.abs(p[0] - p[1]).mean())
        if ok and c < coste_y:
            mejor_y, coste_y = d, c

    # --- horizontal: los dos laterales y el centro --------------------- #
    mejor_x, coste_x = 0, float("inf")
    for e in range(-BUSCA, BUSCA + 1):
        c = 0.0
        ok = True
        for y0, y1, x0, x1 in VER:
            p = recortar(ref, img, y0, y1, x0, x1, mejor_y, e)
            if p is None:
                ok = False
                break
            c += float(np.abs(p[0] - p[1]).mean())
        if ok and c < coste_x:
            mejor_x, coste_x = e, c
    return mejor_x, mejor_y, coste_y, coste_x


def frames(cual: str) -> tuple[list[str], list[int], int]:
    if cual == "dura":
        nom = sorted((f for f in os.listdir(CAP) if f.startswith("f")
                      and f.endswith(".png")), key=lambda s: int(s[1:-4]))
        return ([os.path.join(CAP, f) for f in nom],
                [int(f[1:-4]) for f in nom], 2600)
    nom = sorted((f for f in os.listdir(M7) if f.startswith("t")
                  and f.endswith(".png") and f[1:-4].isdigit()))
    return ([os.path.join(M7, f) for f in nom],
            [int(f[1:-4]) for f in nom], 400)


def leer_rasgos() -> dict[int, tuple[float, float]]:
    out = {}
    p = os.path.join(SALIDA, "fisica_original.csv")
    if not os.path.exists(p):
        return out
    with open(p, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            try:
                f = int(float(r["frame"]))
                x, y = float(r["pan_x"]), float(r["pan_y"])
            except (KeyError, TypeError, ValueError):
                continue
            if math.isnan(x) or math.isnan(y):
                continue
            out[f] = (x, y)
    return out


def resumen(v: list[float], nombre: str) -> None:
    s = sorted(v)
    print(f"  {nombre}: min={s[0]:+7.1f} p1={s[int(len(s)*0.01)]:+7.1f} "
          f"p5={s[int(len(s)*0.05)]:+7.1f} med={s[len(s)//2]:+7.1f} "
          f"p95={s[int(len(s)*0.95)]:+7.1f} p99={s[int(len(s)*0.99)]:+7.1f} "
          f"max={s[-1]:+7.1f}")


def main() -> int:
    cual = sys.argv[1] if len(sys.argv) > 1 else "noche"
    ref_n = int(sys.argv[2]) if len(sys.argv) > 2 else None
    paths, nums, ref_def = frames(cual)
    ref_n = ref_n or ref_def
    idx = nums.index(ref_n) if ref_n in nums else 0
    ref_path = paths[idx]
    print(f"=== paneo por bandas: {cual}  referencia {os.path.basename(ref_path)}")
    ref = grises(ref_path)

    filas = []
    for p, n in zip(paths, nums):
        dx, dy, cy, cx = medir(ref, grises(p))
        filas.append((n, dx, dy, cy, cx))

    cy = sorted(f[3] for f in filas)
    cx = sorted(f[4] for f in filas)
    umbral_y = cy[int(len(cy) * 0.60)] * 2.5
    umbral_x = cx[int(len(cx) * 0.60)] * 2.5
    buenos = [f for f in filas if f[3] <= umbral_y and f[4] <= umbral_x]
    print(f"frames medibles: {len(buenos)}/{len(filas)}  "
          f"(umbral coste y={umbral_y:.1f} x={umbral_x:.1f})")

    print("\nPANE (px respecto al frame de referencia):")
    resumen([float(f[1]) for f in buenos], "x (izq/dcha)")
    resumen([float(f[2]) for f in buenos], "y (arr/abajo)")

    # --- contra los rasgos -------------------------------------------- #
    rasgos = leer_rasgos()
    if rasgos and ref_n in rasgos:
        rx, ry = rasgos[ref_n]
        p = [(f, f[1] - (rasgos[f[0]][0] - rx), f[2] - (rasgos[f[0]][1] - ry))
             for f in buenos if f[0] in rasgos]
        print(f"\ncontra fisica_original.csv ({len(p)} frames):")
        for nombre, i in (("x", 1), ("y", 2)):
            d = [t[i] for t in p]
            cero = sum(1 for v in d if abs(v) < 0.5)
            a = sorted(abs(v) for v in d)
            print(f"  dif {nombre}: ==0 {cero}/{len(d)}  "
                  f"med={a[len(a)//2]:.2f} p90={a[int(len(a)*0.9)]:.2f} "
                  f"max={a[-1]:.2f}")

    # --- histogramas ---------------------------------------------------- #
    for nombre, i in (("x", 1), ("y", 2)):
        print(f"\nhistograma de {nombre} (4 px por celda):")
        c: dict[int, int] = {}
        for f in buenos:
            k = int(math.floor(f[i] / 4.0)) * 4
            c[k] = c.get(k, 0) + 1
        m = max(c.values())
        for k in sorted(c):
            print(f"  {k:+5d} | {'#' * max(1, int(48 * c[k] / m))} {c[k]}")

    # --- mesetas -------------------------------------------------------- #
    print("\nmesetas de >=8 frames:")
    for nombre, i in (("x", 1), ("y", 2)):
        vals = [f[i] for f in buenos]
        act, n, out = vals[0], 1, []
        for v in vals[1:]:
            if v == act:
                n += 1
            else:
                if n >= 8:
                    out.append((act, n))
                act, n = v, 1
        if n >= 8:
            out.append((act, n))
        out.sort(key=lambda t: -t[1])
        for v, k in out[:10]:
            print(f"  {nombre}={v:+5d}  {k} frames")

    salida = os.path.join(SALIDA, f"bandas_{cual}.csv")
    with open(salida, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["frame", "pan_x", "pan_y", "coste_y", "coste_x", "bueno"])
        for f in filas:
            w.writerow([f[0], f[1], f[2], round(f[3], 3), round(f[4], 3),
                        int(f in buenos)])
    print(f"\nsalida: {salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
