"""jugadores_origen.py - ¿Dónde están los jugadores del ORIGINAL?

Pregunta abierta desde hace tiempo: en orig400.png el jugador lejano ocupa
x0..27, cortado contra el borde izquierdo, mientras que el de la réplica jamás
baja de x103.  Con UN frame no se puede saber si eso es normal o un fallo; con
los 2400 de m7probe sí.

El truco es que la clasificación por COLOR es independiente del paneo: la pista
noche solo tiene un puñado de colores exactos (SNES sin antialiasing), y el
jugador se dibuja con otros.  Así que no hace falta alinear nada.

Salida: salida/jugadores_original.csv y un resumen por pantalla.
"""

from __future__ import annotations

import os
import sys

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

M7 = r"R:\Documents\Mesen2\LuaScriptData\m7probe"
SALIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "salida")

# Los colores de la escena de la pista noche, medidos uno a uno.  TODO lo que
# no es esto y no es la pelota ni su sombra es un JUGADOR (o el HUD).
FONDO = [
    (57, 90, 132), (49, 82, 123), (66, 82, 99), (74, 90, 107),   # pista
    (181, 181, 198), (148, 148, 165),                              # lineas
    (74, 82, 49), (140, 148, 255),                                 # malla
    (165, 165, 165),                                               # cable
    (123, 123, 115), (148, 148, 140), (41, 74, 82),                # poste
    (189, 173, 0),                                                 # pelota
    (0, 0, 0),                                                     # sombra
]
HUD = [(255, 255, 255), (0, 0, 0)]


def componentes(m: np.ndarray, min_px: int = 25):
    """Bounding boxes de los grupos de pixeles de `m`, con scipy."""
    from scipy import ndimage
    lab, n = ndimage.label(m, structure=np.ones((3, 3), int))
    if n == 0:
        return []
    out = []
    for k in range(1, n + 1):
        sel = lab == k
        nn = int(sel.sum())
        if nn < min_px:
            continue
        ys, xs = np.nonzero(sel)
        out.append((int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()), nn))
    out.sort(key=lambda t: -t[4])
    return out


def main() -> None:
    os.makedirs(SALIDA, exist_ok=True)
    files = sorted(f for f in os.listdir(M7)
                   if f.endswith(".png") and f.startswith("t") and f[1:-4].isdigit())
    print(f"frames: {len(files)}")
    fondo = np.array(FONDO, dtype=np.int16)
    filas = []
    for i, fn in enumerate(files):
        a = np.asarray(Image.open(os.path.join(M7, fn)).convert("RGB")).astype(np.int16)
        d = np.abs(a[:, :, None, :] - fondo[None, None, :, :]).sum(axis=3)
        otro = (d.min(axis=2) > 12)          # ni un color de la escena
        # OJO: NO se enmascara ninguna esquina.  El jugador lejano vive en la
        # esquina superior izquierda (orig400: x0..27 y20..45) y al enmascarar
        # el HUD ahi se le comia el sujeto de medicion.  En su lugar se filtra
        # por TAMANO de sprite: un jugador mide como mucho 64x64 y entre 25 y
        # 1200 px; el panel del marcador se pasa de ancho y se descarta solo.
        cs = componentes(otro, 25)
        cs = [c for c in cs
              if c[4] <= 1200 and (c[2] - c[0]) <= 64 and (c[3] - c[1]) <= 64]
        cs = (cs + [None] * 4)[:4]
        fila = [i + 1]
        for c in cs:
            fila.extend([np.nan] * 5 if c is None else list(c))
        filas.append(fila)
        if i % 400 == 0:
            print(f"   ...{i}/{len(files)}")

    with open(os.path.join(SALIDA, "jugadores_original.csv"), "w",
              encoding="utf-8") as fh:
        fh.write("frame,c0x0,c0y0,c0x1,c0y1,c0n,c1x0,c1y0,c1x1,c1y1,c1n,"
                 "c2x0,c2y0,c2x1,c2y1,c2n,c3x0,c3y0,c3x1,c3y1,c3n\n")
        for r in filas:
            fh.write(",".join(str(v) for v in r) + "\n")

    # ---- resumen
    arr = np.array([[v if isinstance(v, (int, np.integer)) else np.nan
                     for v in r] for r in filas], dtype=float)
    print("\ncomponentes no-fondo (>=25 px), top 4 por frame")
    print("  frame   componente0 (x0..x1, y0..y1, px)   componente1")
    for f in (0, 399, 799, 1199, 1599, 1999, 2399):
        if f >= len(arr):
            continue
        r = arr[f]
        s = ""
        for k in (0, 1):
            b = 1 + k * 5
            if np.isfinite(r[b]):
                s += f"   x{int(r[b])}..{int(r[b+2])} y{int(r[b+1])}..{int(r[b+3])} ({int(r[b+4])})"
            else:
                s += "   -"
        print(f"  {int(r[0]):5d}{s}")

    print("\nestadística de la x MINIMA y MAXIMA de cada componente grande")
    for k in (0, 1, 2):
        b = 1 + k * 5
        m = np.isfinite(arr[:, b]) & (arr[:, b + 4] >= 25)
        if m.sum() == 0:
            continue
        x0 = arr[m, b]
        x1 = arr[m, b + 2]
        y0 = arr[m, b + 1]
        y1 = arr[m, b + 3]
        print(f"  comp{k}: n={int(m.sum()):4d}  x0 min={int(x0.min()):3d} "
              f"med={int(np.median(x0)):3d} max={int(x0.max()):3d}   "
              f"x1 min={int(x1.min()):3d} med={int(np.median(x1)):3d} "
              f"max={int(x1.max()):3d}   y0 med={int(np.median(y0)):3d} "
              f"y1 med={int(np.median(y1)):3d}")
    print("\ncomponentes cuyo borde de ARRIBA esta en y<70 (candidatos a")
    print("jugador lejano, que en orig400 esta en x0..27 y20..45):")
    for k in (0, 1, 2, 3):
        b = 1 + k * 5
        m = np.isfinite(arr[:, b]) & (arr[:, b + 1] < 70) & (arr[:, b + 4] >= 25)
        if m.sum() == 0:
            continue
        x0 = arr[m, b]
        y0 = arr[m, b + 1]
        y1 = arr[m, b + 3]
        n = int(m.sum())
        print(f"  comp{k}: n={n:4d}  x0 min={int(x0.min()):3d} "
              f"p10={int(np.percentile(x0,10)):3d} med={int(np.median(x0)):3d} "
              f"p90={int(np.percentile(x0,90)):3d} max={int(x0.max()):3d}   "
              f"y0 med={int(np.median(y0)):3d}  y1 med={int(np.median(y1)):3d}")
    print("\n  la réplica mide, para referencia:")
    print("    cerca  x149..169 y168..197   lejos x103..136 y28..76  (en orig400: x0..27 y20..45)")


if __name__ == "__main__":
    main()
