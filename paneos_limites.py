#!/usr/bin/env python3
"""Los LIMITES del paneo de camara, medidos en los registros del PPU.

Dos preguntas, contestadas con el ROM y no con la intuicion:

  1. hasta donde panea el original en HORIZONTAL (left/right) y en VERTICAL
     (up/down) durante el partido;
  2. que los gobierna: la pelota, un tope, o los dos.

Fuentes:

  * `m7scroll.txt`  -> 7200 frames de los registros de scroll, tal cual salen
    del emulador (ppu.layers[i].hscroll/vscroll y ppu.mode7.*).
  * `salida/fisica_original.csv` -> los mismos frames (los `t*.png` de
    m7probe) con el paneo ya medido en pixeles por `fisica_original.py`.

Salida: rangos, histogramas, y la regla (relacion pan <-> pelota) para ver
donde satura.

Uso:
    python paneos_limites.py
"""

from __future__ import annotations

import collections
import csv
import math
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(BASE, "salida")
M7 = r"K:\Documents\Mesen2\LuaScriptData\m7probe"


# --------------------------------------------------------------------------- #
#  1. lectura de los registros
# --------------------------------------------------------------------------- #
def leer_scroll() -> tuple[list[str], list[dict[str, str]]]:
    """Devuelve (claves, filas) de m7scroll.txt."""
    path = os.path.join(M7, "m7scroll.txt")
    claves: list[str] = []
    filas: list[dict[str, str]] = []
    lineas = [s.rstrip("\n") for s in open(path, encoding="utf-8",
                                            errors="replace")]
    # cabecera: "=== CLAVES ===" y luego 74 lineas con dos espacios
    for s in lineas:
        if s.startswith("  ") and s.strip() and not s.startswith("\t"):
            claves.append(s.strip())
        elif claves:
            break
    # la lista de columnas es la misma, con "frame" delante, una por linea
    i_col = next((i for i, s in enumerate(lineas) if s == "frame"), None)
    if i_col is None:
        raise SystemExit("no encuentro la cabecera de columnas")
    cols = ["frame"] + claves
    for s in lineas[i_col + 1:]:
        if "\t" not in s:
            continue
        v = s.split("\t")
        if len(v) != len(cols):
            continue
        filas.append(dict(zip(cols, v)))
    return claves, filas


def rango(vals: list[float]) -> str:
    if not vals:
        return "(vacio)"
    vals = sorted(vals)
    return (f"n={len(vals):5d}  min={vals[0]:8.2f}  "
            f"p1={vals[int(len(vals) * 0.01)]:8.2f}  "
            f"med={vals[len(vals) // 2]:8.2f}  "
            f"p99={vals[int(len(vals) * 0.99)]:8.2f}  "
            f"max={vals[-1]:8.2f}")


# --------------------------------------------------------------------------- #
#  2. el paneo medido en pixeles
# --------------------------------------------------------------------------- #
def leer_medicion() -> list[dict[str, float]]:
    path = os.path.join(SALIDA, "fisica_original.csv")
    out = []
    with open(path, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            d = {}
            for k, v in r.items():
                try:
                    f = float(v)
                except (TypeError, ValueError):
                    f = float("nan")
                d[k] = f
            out.append(d)
    return out


def hist(vals: list[float], etiqueta: str, bins: int = 40) -> None:
    vals = [v for v in vals if not math.isnan(v)]
    if not vals:
        print(f"  {etiqueta}: sin datos")
        return
    lo, hi = min(vals), max(vals)
    paso = (hi - lo) / bins if hi > lo else 1.0
    c = collections.Counter(int((v - lo) / paso) for v in vals)
    print(f"  {etiqueta}: {rango(vals)}")
    print(f"    tope -1 {lo:+8.2f}   tope +1 {hi:+8.2f}")
    barras = sorted(c.items())
    top = max(c.values())
    for i in range(bins):
        n = c.get(i, 0)
        if n == 0:
            continue
        x = lo + (i + 0.5) * paso
        print(f"    {x:+8.2f} | {'#' * max(1, int(48 * n / top))} {n}")


def corridas(vals: list[float], tol: float = 0.6) -> list[tuple[float, int]]:
    """Rachas de frames seguidos con el paneo en un mismo valor (mesetas)."""
    out: list[tuple[float, int]] = []
    if not vals:
        return out
    act, n = vals[0], 1
    for v in vals[1:]:
        if abs(v - act) <= tol:
            act = (act * n + v) / (n + 1)
            n += 1
        else:
            out.append((act, n))
            act, n = v, 1
    out.append((act, n))
    return out


def main() -> int:
    claves, filas = leer_scroll()
    print(f"=== 1. REGISTROS DE SCROLL ({len(filas)} frames) ===")
    print(f"claves: {len(claves)}")

    numericas = [k for k in claves if k.startswith(("ppu.", "spc."))]
    series: dict[str, list[float]] = {k: [] for k in numericas}
    for f in filas:
        for k in numericas:
            v = f.get(k, "")
            try:
                fv = float(v)
            except (TypeError, ValueError):
                continue
            if math.isnan(fv):
                continue
            series[k].append(fv)

    # solo las que se mueven de verdad
    variables = []
    for k in numericas:
        v = series[k]
        if len(set(v)) > 1:
            variables.append(k)
    print(f"claves que varian: {len(variables)}")
    for k in variables:
        print(f"  {k:34s} {rango(series[k])}  distintos={len(set(series[k]))}")

    # ------------------------------------------------------------------ #
    #  2. que ve el pixel
    # ------------------------------------------------------------------ #
    print()
    med = leer_medicion()
    print(f"=== 2. PANE MEDIDO EN PIXELES ({len(med)} frames) ===")
    px = [m["pan_x"] for m in med]
    py = [m["pan_y"] for m in med]
    hist([v for v in px if not math.isnan(v)], "pan_x (izq/dcha)")
    print()
    hist([v for v in py if not math.isnan(v)], "pan_y (arr/abajo)")

    # ------------------------------------------------------------------ #
    #  3. mesetas: ahi esta el tope
    # ------------------------------------------------------------------ #
    print()
    print("=== 3. MESETAS (donde la camara se queda clavada) ===")
    for etiqueta, vals in (("pan_x", px), ("pan_y", py)):
        limpio = [v for v in vals if not math.isnan(v)]
        mes = [(v, n) for v, n in corridas(limpio) if n >= 6]
        mes.sort(key=lambda t: -t[1])
        print(f"  {etiqueta}: {len(mes)} mesetas de >=6 frames")
        for v, n in mes[:14]:
            print(f"    {v:+8.2f}  {n} frames seguidos")

    # ------------------------------------------------------------------ #
    #  4. que los gobierna: pan contra la pelota
    # ------------------------------------------------------------------ #
    print()
    print("=== 4. PANE CONTRA LA PELOTA ===")
    # pan_x  vs  pel_x - pan_x  (x sin paneo, centrada)
    pares_x, pares_y = [], []
    for m in med:
        if not any(math.isnan(m[k]) for k in ("pan_x", "pan_y", "pel_x",
                                              "sombra_y")):
            u = m["pel_x"] - m["pan_x"] - 128.0      # pelota sin paneo
            pares_x.append((u, m["pan_x"]))
            # sombra sin paneo -> profundidad; pan_y contra esa
            v = m["sombra_y"] - m["pan_y"]
            pares_y.append((v, m["pan_y"]))
    print(f"  pares x: {len(pares_x)}   pares y: {len(pares_y)}")

    def relacion(pares, etiqueta, cortes):
        print(f"  {etiqueta}:")
        for a, b in zip(cortes, cortes[1:]):
            sel = [p for p in pares if a <= p[0] < b]
            if not sel:
                continue
            pans = sorted(p[1] for p in sel)
            print(f"    {a:+8.1f} .. {b:+8.1f}  n={len(sel):4d}  "
                  f"pan med={pans[len(pans) // 2]:+7.2f}  "
                  f"min={pans[0]:+7.2f}  max={pans[-1]:+7.2f}")

    relacion(pares_x, "pan_x por x de la pelota SIN paneo",
             [-260, -220, -180, -140, -100, -60, -20, 20, 60, 100, 140,
              180, 220, 260, 300])
    relacion(pares_y, "pan_y por fila de la sombra SIN paneo",
             [40, 70, 90, 110, 130, 150, 170, 190, 210, 230, 250, 270])

    return 0


if __name__ == "__main__":
    sys.exit(main())
