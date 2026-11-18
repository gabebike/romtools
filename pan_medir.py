#!/usr/bin/env python3
"""El paneo medido POR IMAGEN, validado contra el ya medido por rasgos.

Registra cada frame contra el de referencia con correlacion de fase, usando
SOLO la banda de la pista (filas 44..206), que es donde hay lineas: la de
fondo lejano (44) y la cercana (204) fijan el vertical, y los laterales
(x~22 y x~232) fijan el horizontal.  Las bandas de arriba y de abajo estan
vacias en la pista noche, y por eso daban ruido.

Luego compara contra `fisica_original.csv`, que mide el paneo por rasgos
(bordes_laterales y fila_fondo).  Si las dos dan lo mismo, las dos valen.

Uso:
    python pan_medir.py            # la pista noche (m7probe/t*.png)
    python pan_medir.py dura       # la dura (captura/f*.png)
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
CAP = r"R:\Documents\Mesen2\LuaScriptData\captura"

BANDA = (44, 207)          # filas que se usan para registrar


def grises(path: str) -> np.ndarray:
    return np.asarray(Image.open(path).convert("L")).astype(np.float64)


def desplazamiento(ref: np.ndarray, img: np.ndarray) -> tuple[int, int, float]:
    """(dx, dy, nitidez): cuanto hay que mover el CONTENIDO de `ref` para
    casar con `img`.  La correlacion de fase devuelve el signo invertido."""
    a = ref.copy()
    b = img.copy()
    m = np.ones_like(a)
    m[BANDA[0]:BANDA[1]] = 0.0
    a[m > 0] = 0.0
    b[m > 0] = 0.0
    a -= a.mean()
    b -= b.mean()
    fa, fb = np.fft.rfft2(a), np.fft.rfft2(b)
    r = fa * np.conj(fb)
    mm = np.abs(r)
    mm[mm == 0] = 1e-9
    c = np.fft.irfft2(r / mm, s=a.shape)
    i = int(np.argmax(c))
    dy, dx = divmod(i, a.shape[1])
    if dy > a.shape[0] // 2:
        dy -= a.shape[0]
    if dx > a.shape[1] // 2:
        dx -= a.shape[1]
    pico = float(c.max())
    resto = float(np.sort(c.ravel())[-20:-1].mean())
    return -dx, -dy, pico / max(resto, 1e-9)     # signo corregido


def prueba() -> bool:
    r = np.random.default_rng(0).normal(size=(224, 256))
    ok = True
    for dy, dx in ((5, -7), (-13, 21), (25, -30)):
        img = np.roll(np.roll(r, dy, axis=0), dx, axis=1)
        g = desplazamiento(r, img)
        if (g[0], g[1]) != (dx, dy):
            print(f"  MAL: pedido ({dx:+d},{dy:+d}) medido ({g[0]:+d},{g[1]:+d})")
            ok = False
    print(f"  prueba unitaria: {'OK' if ok else 'FALLA'}")
    return ok


def leer_rasgos() -> dict[int, tuple[float, float]]:
    path = os.path.join(SALIDA, "fisica_original.csv")
    out = {}
    with open(path, encoding="utf-8") as fh:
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


def lista_frames(cual: str) -> tuple[list[str], list[int]]:
    if cual == "dura":
        nom = sorted((f for f in os.listdir(CAP) if f.startswith("f")
                      and f.endswith(".png")), key=lambda s: int(s[1:-4]))
        return [os.path.join(CAP, f) for f in nom], [int(f[1:-4]) for f in nom]
    nom = sorted((f for f in os.listdir(M7) if f.startswith("t")
                  and f.endswith(".png") and f[1:-4].isdigit()))
    return [os.path.join(M7, f) for f in nom], [int(f[1:-4]) for f in nom]


def main() -> int:
    cual = sys.argv[1] if len(sys.argv) > 1 else "noche"
    print(f"=== paneo por imagen: {cual} ===")
    if not prueba():
        return 1

    paths, frames = lista_frames(cual)
    print(f"frames: {len(paths)}  {frames[0]}..{frames[-1]}")
    ref = grises(paths[0])
    ref_f = frames[0]

    dxs, dys, nits = [], [], []
    for p in paths:
        dx, dy, n = desplazamiento(ref, grises(p))
        dxs.append(float(dx))
        dys.append(float(dy))
        nits.append(n)

    nit = sorted(nits)
    print(f"nitidez: med={nit[len(nit)//2]:.1f}  "
          f"p10={nit[int(len(nit)*0.1)]:.1f}  min={nit[0]:.1f}")

    def resumen(v: list[float], nombre: str) -> None:
        s = sorted(v)
        print(f"  {nombre}: min={s[0]:+7.1f} p1={s[int(len(s)*0.01)]:+7.1f} "
              f"p5={s[int(len(s)*0.05)]:+7.1f} med={s[len(s)//2]:+7.1f} "
              f"p95={s[int(len(s)*0.95)]:+7.1f} p99={s[int(len(s)*0.99)]:+7.1f} "
              f"max={s[-1]:+7.1f}")

    print("PANE ENTERO (relativo al frame de referencia):")
    resumen(dxs, "x (izq/dcha)")
    resumen(dys, "y (arr/abajo)")

    # --- contra los rasgos ------------------------------------------- #
    rasgos = leer_rasgos()
    pares = [(f, dx, dy) for f, dx, dy in zip(frames, dxs, dys)
             if f in rasgos and nits[frames.index(f)] > 4.0]
    if pares:
        print(f"\ncontra los rasgos de fisica_original.csv: {len(pares)} frames")
        ex, ey = [], []
        for f, dx, dy in pares:
            rx, ry = rasgos[f]
            rx0, ry0 = rasgos[ref_f] if ref_f in rasgos else (0.0, 0.0)
            ex.append(dx - (rx - rx0))
            ey.append(dy - (ry - ry0))
        for nombre, e in (("x", ex), ("y", ey)):
            a = sorted(abs(v) for v in e)
            print(f"  dif {nombre}: med={a[len(a)//2]:.2f}  "
                  f"p90={a[int(len(a)*0.9)]:.2f}  max={a[-1]:.2f}  "
                  f"==0: {sum(1 for v in e if abs(v) < 0.5)}/{len(e)}")

    # --- histograma fino ---------------------------------------------- #
    print("\nhistograma de x (5 px por celda):")
    c: dict[int, int] = {}
    for v in dxs:
        c[int(math.floor(v / 5)) * 5] = c.get(int(math.floor(v / 5)) * 5, 0) + 1
    for k in sorted(c):
        print(f"  {k:+5d} | {'#' * max(1, int(50 * c[k] / max(c.values())))} "
              f"{c[k]}")
    print("\nhistograma de y (5 px por celda):")
    c = {}
    for v in dys:
        c[int(math.floor(v / 5)) * 5] = c.get(int(math.floor(v / 5)) * 5, 0) + 1
    for k in sorted(c):
        print(f"  {k:+5d} | {'#' * max(1, int(50 * c[k] / max(c.values())))} "
              f"{c[k]}")

    # --- mesetas ------------------------------------------------------- #
    print("\nmesetas de >=10 frames (aqui es donde la camara esta clavada):")
    for nombre, vals in (("x", dxs), ("y", dys)):
        act, n, lista = vals[0], 1, []
        for v in vals[1:]:
            if v == act:
                n += 1
            else:
                if n >= 10:
                    lista.append((act, n))
                act, n = v, 1
        if n >= 10:
            lista.append((act, n))
        lista.sort(key=lambda t: -t[1])
        for v, k in lista[:8]:
            print(f"  {nombre}={v:+6.0f}  {k} frames")

    # --- salida para otros scripts ------------------------------------- #
    out = os.path.join(SALIDA, f"paneo_{cual}.csv")
    with open(out, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["frame", "pan_x", "pan_y", "nitidez"])
        for f, dx, dy, n in zip(frames, dxs, dys, nits):
            w.writerow([f, dx, dy, round(n, 2)])
    print(f"\nsalida: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
