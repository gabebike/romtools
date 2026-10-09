#!/usr/bin/env python3
"""Mira `bandas_<pista>.csv`: saltos, costes y saltos de continuidad.

Lo que queremos saber es si los extremos del paneo son de verdad (la camara
llega a su tope y se queda) o son fotogramas de transicion, que no son
camara.

Uso:
    python pan_saltos.py noche
"""

from __future__ import annotations

import csv
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(BASE, "salida")


def main() -> int:
    cual = sys.argv[1] if len(sys.argv) > 1 else "noche"
    path = os.path.join(SALIDA, f"bandas_{cual}.csv")
    filas = []
    with open(path, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            filas.append((int(r["frame"]), int(r["pan_x"]), int(r["pan_y"]),
                          float(r["coste_y"]), float(r["coste_x"]),
                          int(r["bueno"])))
    print(f"{path}: {len(filas)} frames, {sum(f[5] for f in filas)} buenos")

    # --- histograma a 1 px, solo buenos -------------------------------- #
    for i, nombre in ((1, "x"), (2, "y")):
        c: dict[int, int] = {}
        for f in filas:
            if f[5]:
                c[f[i]] = c.get(f[i], 0) + 1
        print(f"\n{nombre} a 1 px (buenos):")
        m = max(c.values())
        for k in sorted(c):
            if c[k] >= max(3, m // 60):
                print(f"  {k:+5d} | {'#' * max(1, int(40 * c[k] / m))} {c[k]}")
        print(f"  extremos: min={min(c)} max={max(c)}")

    # --- coste en los extremos ----------------------------------------- #
    print("\ncoste en los frames extremos:")
    buenos = [f for f in filas if f[5]]
    cy = sorted(f[3] for f in buenos)
    cx = sorted(f[4] for f in buenos)
    print(f"  coste_y med={cy[len(cy)//2]:.1f} p90={cy[int(len(cy)*0.9)]:.1f} "
          f"max={cy[-1]:.1f}")
    print(f"  coste_x med={cx[len(cx)//2]:.1f} p90={cx[int(len(cx)*0.9)]:.1f} "
          f"max={cx[-1]:.1f}")
    ext = sorted(buenos, key=lambda f: f[2])[:6] + \
        sorted(buenos, key=lambda f: -f[2])[:6] + \
        sorted(buenos, key=lambda f: f[1])[:4] + \
        sorted(buenos, key=lambda f: -f[1])[:4]
    for f in ext:
        print(f"  frame {f[0]:5d}  pan=({f[1]:+4d},{f[2]:+4d})  "
              f"coste y={f[3]:7.1f} x={f[4]:7.1f}")

    # --- saltos entre frames consecutivos ------------------------------ #
    print("\nlos mayores saltos entre frames consecutivos (buenos los dos):")
    pares = [(a, b) for a, b in zip(filas, filas[1:])
             if a[5] and b[5]]
    saltos = sorted(pares, key=lambda t: -(abs(t[1][1] - t[0][1])
                                           + abs(t[1][2] - t[0][2])))
    for a, b in saltos[:20]:
        d = (b[1] - a[1], b[2] - a[2])
        print(f"  {a[0]:5d}->{b[0]:5d}  d=({d[0]:+4d},{d[1]:+4d})   "
              f"pan {a[1]:+4d},{a[2]:+4d} -> {b[1]:+4d},{b[2]:+4d}")

    # --- cuantos saltos grandes hay ------------------------------------- #
    for tope in (3, 5, 8, 12):
        n = sum(1 for a, b in pares
                if abs(b[1] - a[1]) + abs(b[2] - a[2]) > tope)
        print(f"  saltos con |dx|+|dy| > {tope:2d}: {n} "
              f"({100.0 * n / max(1, len(pares)):.2f} %)")

    # --- en el tiempo: trozos ------------------------------------------- #
    print("\nsecuencias de pan (cambia solo cuando se mueve):")
    trozos = []
    act = filas[0]
    for f in filas[1:]:
        if f[1] == act[1] and f[2] == act[2]:
            continue
        trozos.append((act[0], f[0] - 1, act[1], act[2]))
        act = f
    trozos.append((act[0], filas[-1][0], act[1], act[2]))
    trozos = [t for t in trozos if t[1] - t[0] >= 4]
    trozos.sort(key=lambda t: -(t[1] - t[0]))
    for a, b, x, y in trozos[:25]:
        print(f"  frames {a:5d}..{b:5d} ({b - a + 1:4d} frames)  "
              f"pan=({x:+4d},{y:+4d})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
