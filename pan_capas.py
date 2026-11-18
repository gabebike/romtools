#!/usr/bin/env python3
"""¿Que se mueve y que no, cuando la camara panea?

Divide la captura en tres bandas y registra cada una por separado contra el
mismo frame de referencia:

    publico  (filas   0..45)   <- fondo lejano
    pista    (filas  60..200)  <- la pista
    suelo    (filas 208..223)  <- fondo cercano

Si las tres dan el mismo (dx, dy), la pantalla entera se desplaza y la
correlacion de fase es fiable.  Si no, hay capas que no panean igual.

Uso:
    python pan_capas.py [paso]
"""

from __future__ import annotations

import os
import sys

import numpy as np
from PIL import Image

M7 = r"R:\Documents\Mesen2\LuaScriptData\m7probe"
CAP = r"R:\Documents\Mesen2\LuaScriptData\captura"

BANDAS = {"publico": (0, 46), "pista": (60, 201), "suelo": (208, 224)}


def grises(path: str) -> np.ndarray:
    return np.asarray(Image.open(path).convert("L")).astype(np.float64)


def desplazamiento(ref: np.ndarray, img: np.ndarray,
                   banda: tuple[int, int] | None = None) -> tuple[int, int, float]:
    a = ref.copy()
    b = img.copy()
    if banda is not None:
        y0, y1 = banda
        m = np.ones_like(a)
        m[y0:y1] = 0.0
        a[m > 0] = 0.0
        b[m > 0] = 0.0
    a -= a.mean()
    b -= b.mean()
    fa, fb = np.fft.rfft2(a), np.fft.rfft2(b)
    r = fa * np.conj(fb)
    m2 = np.abs(r)
    m2[m2 == 0] = 1e-9
    c = np.fft.irfft2(r / m2, s=a.shape)
    i = int(np.argmax(c))
    dy, dx = divmod(i, a.shape[1])
    if dy > a.shape[0] // 2:
        dy -= a.shape[0]
    if dx > a.shape[1] // 2:
        dx -= a.shape[1]
    pico = float(c.max())
    resto = float(np.sort(c.ravel())[-20:-1].mean())
    return dy, dx, pico / max(resto, 1e-9)


def prueba_unitaria() -> None:
    """Desplazamiento conocido: si la correlacion no lo devuelve, esta mal."""
    ref = np.random.default_rng(0).normal(size=(224, 256))
    for dy, dx in ((0, 0), (5, -7), (-13, 21), (25, -30)):
        img = np.roll(np.roll(ref, dy, axis=0), dx, axis=1)
        gdy, gdx, n = desplazamiento(ref, img)
        ok = "OK " if (gdy, gdx) == (dy, dx) else "MAL"
        print(f"  {ok} desplazamiento pedido ({dy:+3d},{dx:+3d}) "
              f"medido ({gdy:+3d},{gdx:+3d})  nitidez={n:.1f}")


def leer_scroll() -> dict[int, tuple[float, float]]:
    lineas = [s.rstrip("\n") for s in open(os.path.join(M7, "m7scroll.txt"),
                                           encoding="utf-8", errors="replace")]
    claves = []
    for s in lineas:
        if s.startswith("  ") and s.strip():
            claves.append(s.strip())
        elif claves:
            break
    cols = ["frame"] + claves
    ih, iv = cols.index("ppu.layers[0].hscroll"), cols.index("ppu.layers[0].vscroll")
    out = {}
    for s in lineas:
        if "\t" not in s:
            continue
        v = s.split("\t")
        if len(v) != len(cols):
            continue
        try:
            out[int(float(v[0]))] = (float(v[ih]), float(v[iv]))
        except ValueError:
            continue
    return out


def main() -> int:
    print("=== prueba unitaria de la correlacion ===")
    prueba_unitaria()

    paso = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    caps = sorted((f for f in os.listdir(CAP) if f.startswith("f")
                   and f.endswith(".png")), key=lambda s: int(s[1:-4]))
    refp = os.path.join(CAP, caps[0])
    ref = grises(refp)
    reg = leer_scroll()
    print(f"\nreferencia {caps[0]}   paso {paso}")
    print(" frame |  publico   |   pista    |   suelo    |  registro "
          "128-h  128-v")
    print("       |  dx   dy  n |  dx   dy  n |  dx   dy  n |")
    for f in caps[::paso]:
        fr = int(f[1:-4])
        img = grises(os.path.join(CAP, f))
        celdas = []
        for nombre in ("publico", "pista", "suelo"):
            dy, dx, n = desplazamiento(ref, img, BANDAS[nombre])
            celdas.append(f"{dx:+4d} {dy:+4d} {n:4.1f}")
        h, v = reg.get(fr, (float("nan"), float("nan")))
        print(f" {fr:5d} | {celdas[0]} | {celdas[1]} | {celdas[2]} | "
              f"{128 - h:+6.0f} {128 - v:+6.0f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
