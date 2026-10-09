#!/usr/bin/env python3
"""El paneo MEDIDO EN PIXELES contra el paneo de los REGISTROS DEL PPU.

Dos fuentes independientes de la misma verdad:

  * las capturas del emulador, registradas frame a frame (correlacion de fase,
    asi sale el desplazamiento entero (dx, dy) de toda la imagen);
  * `m7scroll.txt`, con layers[0].hscroll y layers[0].vscroll frame a frame.

Si las dos series casan, la ley del paneo queda cerrada y ademas sale el SIGNO:
que hscroll crecido mueve la imagen a izquierda o a derecha.

Se comprueba con dos series distintas:

  * `m7probe/cam####.png` (45 frames, uno cada 120) contra los registros de
    esos mismos frames;
  * `captura/f2600..f4400` (1801 frames) contra los registros 2600..4400.

Uso:
    python pan_cotejo.py
"""

from __future__ import annotations

import os
import sys

import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
M7 = r"K:\Documents\Mesen2\LuaScriptData\m7probe"
CAP = r"K:\Documents\Mesen2\LuaScriptData\captura"


# --------------------------------------------------------------------------- #
def leer_scroll() -> dict[int, tuple[float, float]]:
    """frame -> (hscroll BG1, vscroll BG1)"""
    lineas = [s.rstrip("\n") for s in open(os.path.join(M7, "m7scroll.txt"),
                                           encoding="utf-8", errors="replace")]
    claves = []
    for s in lineas:
        if s.startswith("  ") and s.strip():
            claves.append(s.strip())
        elif claves:
            break
    cols = ["frame"] + claves
    ih = cols.index("ppu.layers[0].hscroll")
    iv = cols.index("ppu.layers[0].vscroll")
    out: dict[int, tuple[float, float]] = {}
    for s in lineas:
        if "\t" not in s:
            continue
        v = s.split("\t")
        if len(v) != len(cols):
            continue
        try:
            f = int(float(v[0]))
            out[f] = (float(v[ih]), float(v[iv]))
        except ValueError:
            continue
    return out


def grises(path: str) -> np.ndarray:
    return np.asarray(Image.open(path).convert("L")).astype(np.float64)


def desplazamiento(ref: np.ndarray, img: np.ndarray) -> tuple[int, int, float]:
    """(dy, dx, nitidez) de `img` respecto de `ref`, correlacion de fase."""
    a = ref - ref.mean()
    b = img - img.mean()
    fa = np.fft.rfft2(a)
    fb = np.fft.rfft2(b)
    r = fa * np.conj(fb)
    m = np.abs(r)
    m[m == 0] = 1e-9
    c = np.fft.irfft2(r / m, s=a.shape)
    i = int(np.argmax(c))
    dy, dx = divmod(i, a.shape[1])
    if dy > a.shape[0] // 2:
        dy -= a.shape[0]
    if dx > a.shape[1] // 2:
        dx -= a.shape[1]
    pico = float(c.max())
    resto = float(np.sort(c.ravel())[-20:-1].mean())
    nitidez = pico / max(resto, 1e-9)
    return dy, dx, nitidez


def serie(paths: list[str], ref: str) -> list[tuple[int, int, float]]:
    r = grises(ref)
    out = []
    for p in paths:
        dy, dx, n = desplazamiento(r, grises(p))
        out.append((dx, dy, n))
    return out


def resumen(vals: list[float], nombre: str) -> None:
    v = sorted(vals)
    if not v:
        print(f"  {nombre}: vacio")
        return
    print(f"  {nombre}: n={len(v):5d} min={v[0]:+7.1f} "
          f"p5={v[int(len(v)*0.05)]:+7.1f} med={v[len(v)//2]:+7.1f} "
          f"p95={v[int(len(v)*0.95)]:+7.1f} max={v[-1]:+7.1f}  "
          f"distintos={len(set(v))}")


def corr(xs: list[float], ys: list[float]) -> float:
    n = len(xs)
    if n < 3:
        return float("nan")
    mx, my = sum(xs) / n, sum(ys) / n
    sxy = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
    sxx = sum((a - mx) ** 2 for a in xs)
    syy = sum((b - my) ** 2 for b in ys)
    if sxx == 0 or syy == 0:
        return float("nan")
    return sxy / (sxx * syy) ** 0.5


def comparar(nombre: str, frames: list[int], despl: list[tuple[int, int, float]],
             reg: dict[int, tuple[float, float]]) -> None:
    print()
    print(f"=== {nombre} ===")
    buenas = [(f, d) for f, d in zip(frames, despl) if d[2] > 4.0]
    print(f"  frames con pico nitido (>4): {len(buenas)} de {len(frames)}")
    dxs = [float(d[0]) for _f, d in buenas]
    dys = [float(d[1]) for _f, d in buenas]
    resumen(dxs, "dx (px de imagen)")
    resumen(dys, "dy (px de imagen)")

    pares = [(f, d, reg[f]) for f, d in buenas if f in reg]
    if not pares:
        print("  NO HAY REGISTROS para esos frames")
        return
    print(f"  con registro: {len(pares)}")

    # horizontal: dx contra 128 - hscroll
    for etiqueta, eje in (("HORIZONTAL", 0), ("VERTICAL", 1)):
        xs, ys = [], []
        for _f, d, (h, v) in pares:
            r = 128.0 - (h if eje == 0 else v)
            xs.append(r)
            ys.append(float(d[eje]))
        print(f"  {etiqueta}: r={corr(xs, ys):+.4f}   "
              f"registro 128-s [{min(xs):+.0f}..{max(xs):+.0f}]   "
              f"imagen [{min(ys):+.0f}..{max(ys):+.0f}]")
        # tabla cruzada: cuanto mide la imagen por px de registro
        tab: dict[int, list[float]] = {}
        for r, y in zip(xs, ys):
            tab.setdefault(int(r), []).append(y)
        claves = sorted(tab)
        print("     128-s |   n | imagen min..max (med)")
        for k in claves:
            v = sorted(tab[k])
            print(f"     {k:+6d} | {len(v):4d} | {v[0]:+5.0f}..{v[-1]:+5.0f} "
                  f"({v[len(v)//2]:+5.1f})")


def main() -> int:
    reg = leer_scroll()
    print(f"registros: {len(reg)} frames  "
          f"({min(reg)}..{max(reg)})")

    # ---- serie 1: cam####.png ---------------------------------------- #
    cam = sorted(f for f in os.listdir(M7)
                 if f.startswith("cam") and f.endswith(".png"))
    frames1 = [int(f[3:7]) for f in cam]
    paths1 = [os.path.join(M7, f) for f in cam]
    print(f"\ncam: {len(cam)} frames  {frames1[0]}..{frames1[-1]}")
    ref1 = min(paths1, key=lambda p: abs(int(os.path.basename(p)[3:7]) - 3600))
    print(f"referencia: {os.path.basename(ref1)}")
    d1 = serie(paths1, ref1)
    comparar("cam####.png vs registros", frames1, d1, reg)

    # ---- serie 2: captura/f####.png ----------------------------------- #
    caps = sorted((f for f in os.listdir(CAP)
                   if f.startswith("f") and f.endswith(".png")),
                  key=lambda s: int(s[1:-4]))
    frames2 = [int(f[1:-4]) for f in caps]
    paths2 = [os.path.join(CAP, f) for f in caps]
    print(f"\ncaptura: {len(caps)} frames  {frames2[0]}..{frames2[-1]}")
    ref2 = paths2[0]
    print(f"referencia: {os.path.basename(ref2)}")
    d2 = serie(paths2, ref2)
    comparar("captura/f2600..f4400 vs registros", frames2, d2, reg)
    return 0


if __name__ == "__main__":
    sys.exit(main())
