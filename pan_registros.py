#!/usr/bin/env python3
"""Cruza el paneo MEDIDO EN PIXELES con los REGISTROS del PPU.

`fisica_original.csv` trae frame, pan_x, pan_y medidos en las imagenes;
`m7scroll.txt` trae los mismos frames con layers[0].hscroll / vscroll.
Si las dos medidas dicen lo mismo, la ley del paneo esta cerrada; si no,
alguno de los dos canales mide otra cosa.

Uso:
    python pan_registros.py
"""

from __future__ import annotations

import csv
import math
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(BASE, "salida")
M7 = r"K:\Documents\Mesen2\LuaScriptData\m7probe"


def leer_scroll() -> dict[int, dict[str, float]]:
    lineas = [s.rstrip("\n") for s in open(os.path.join(M7, "m7scroll.txt"),
                                           encoding="utf-8", errors="replace")]
    claves = []
    for s in lineas:
        if s.startswith("  ") and s.strip():
            claves.append(s.strip())
        elif claves:
            break
    cols = ["frame"] + claves
    usar = ["frame", "ppu.bgMode", "ppu.layers[0].hscroll",
            "ppu.layers[0].vscroll", "ppu.layers[1].hscroll",
            "ppu.layers[1].vscroll", "ppu.mode7.hscroll",
            "ppu.mode7.vscroll", "ppu.mode7.centerX", "ppu.mode7.centerY",
            "ppu.mode7.matrix[0]", "ppu.mode7.matrix[3]"]
    idx = [cols.index(u) for u in usar]
    out: dict[int, dict[str, float]] = {}
    for s in lineas:
        if "\t" not in s:
            continue
        v = s.split("\t")
        if len(v) != len(cols):
            continue
        try:
            fr = int(float(v[idx[0]]))
        except ValueError:
            continue
        d = {}
        for name, i in zip(usar[1:], idx[1:]):
            try:
                d[name] = float(v[i])
            except ValueError:
                d[name] = float("nan")
        out[fr] = d
    return out


def leer_medicion() -> dict[int, dict[str, float]]:
    path = os.path.join(SALIDA, "fisica_original.csv")
    out = {}
    with open(path, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            d = {}
            for k, v in r.items():
                try:
                    f = float(v)
                except (TypeError, ValueError):
                    f = float("nan")
                d[k] = f
            out[int(d["frame"])] = d
    return out


def corr(xs: list[float], ys: list[float]) -> float:
    n = len(xs)
    if n < 3:
        return float("nan")
    mx = sum(xs) / n
    my = sum(ys) / n
    sxy = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
    sxx = sum((a - mx) ** 2 for a in xs)
    syy = sum((b - my) ** 2 for b in ys)
    if sxx == 0 or syy == 0:
        return float("nan")
    return sxy / math.sqrt(sxx * syy)


def main() -> int:
    reg = leer_scroll()
    med = leer_medicion()
    comunes = sorted(set(reg) & set(med))
    print(f"frames de registro: {len(reg)}   medidos: {len(med)}   "
          f"en los dos: {len(comunes)}")
    if not comunes:
        print("NO SE SOLAPAN: no puedo cruzar nada")
        return 1

    print(f"  frame medido: {min(med)}..{max(med)}")
    print(f"  frame registro: {min(reg)}..{max(reg)}")

    pares = []
    for f in comunes:
        m, r = med[f], reg[f]
        pares.append((f, m, r))
    print(f"solape: {comunes[0]}..{comunes[-1]}")

    # ¿que varia dentro del solape?
    claves = ["ppu.layers[0].hscroll", "ppu.layers[0].vscroll",
              "ppu.layers[1].hscroll", "ppu.layers[1].vscroll"]
    print()
    print("=== registros DENTRO del solape ===")
    for k in claves:
        vals = [r[k] for _f, _m, r in pares]
        print(f"  {k:28s} min={min(vals):7.1f} max={max(vals):7.1f} "
              f"distintos={len(set(vals))}")

    # --- vertical: pan_y contra 128 - vscroll -------------------------- #
    print()
    print("=== VERTICAL: pan_y medido  vs  128 - vscroll ===")
    for k in ("ppu.layers[0].vscroll", "ppu.layers[1].vscroll"):
        xs, ys, resid = [], [], []
        for _f, m, r in pares:
            if math.isnan(m["pan_y"]) or math.isnan(r[k]):
                continue
            xs.append(128.0 - r[k])
            ys.append(m["pan_y"])
            resid.append(m["pan_y"] - (128.0 - r[k]))
        print(f"  {k}: n={len(xs)}  r={corr(xs, ys):+.4f}  "
              f"media(128-v)={sum(xs)/len(xs):+.2f}  "
              f"media(pan)={sum(ys)/len(ys):+.2f}")
        ar = sorted(abs(v) for v in resid)
        print(f"    residuo |med|={ar[len(ar)//2]:.2f}  "
              f"|p90|={ar[int(len(ar)*0.9)]:.2f}  |max|={ar[-1]:.2f}")
        print(f"    128-v rango: {min(xs):+.1f}..{max(xs):+.1f}   "
              f"pan rango: {min(ys):+.1f}..{max(ys):+.1f}")

    # --- horizontal: pan_x contra 128 - hscroll ------------------------ #
    print()
    print("=== HORIZONTAL: pan_x medido  vs  128 - hscroll ===")
    for k in ("ppu.layers[0].hscroll", "ppu.layers[1].hscroll"):
        xs, ys, resid = [], [], []
        for _f, m, r in pares:
            if math.isnan(m["pan_x"]) or math.isnan(r[k]):
                continue
            xs.append(128.0 - r[k])
            ys.append(m["pan_x"])
            resid.append(m["pan_x"] - (128.0 - r[k]))
        if not xs:
            continue
        print(f"  {k}: n={len(xs)}  r={corr(xs, ys):+.4f}  "
              f"media(128-h)={sum(xs)/len(xs):+.2f}  "
              f"media(pan)={sum(ys)/len(ys):+.2f}")
        ar = sorted(abs(v) for v in resid)
        print(f"    residuo |med|={ar[len(ar)//2]:.2f}  "
              f"|p90|={ar[int(len(ar)*0.9)]:.2f}  |max|={ar[-1]:.2f}")
        print(f"    128-h rango: {min(xs):+.1f}..{max(xs):+.1f}   "
              f"pan rango: {min(ys):+.1f}..{max(ys):+.1f}")

    # --- ejemplos sueltos, para verlo a ojo ---------------------------- #
    print()
    print("=== 14 frames al azar (frame, hscroll, 128-h, pan_x medido, "
          "vscroll, 128-v, pan_y medido) ===")
    paso = max(1, len(pares) // 14)
    for f, m, r in pares[::paso][:14]:
        print(f"  {f:5d}  h={r['ppu.layers[0].hscroll']:6.1f} "
              f"{128 - r['ppu.layers[0].hscroll']:+7.1f} "
              f"panx={m['pan_x']:+7.2f}   "
              f"v={r['ppu.layers[0].vscroll']:6.1f} "
              f"{128 - r['ppu.layers[0].vscroll']:+7.1f} "
              f"pany={m['pan_y']:+7.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
