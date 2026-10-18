# -*- coding: utf-8 -*-
# analiza_exps.py - Analiza los volcados de pantalla de los
# experimentos del force-probe de llamadas (fuerza_llam3).
#
# En cada volcado (61184 px ARGB LE = buffer 256x239) se mira la banda
# de llamadas (filas del buffer 179..204 = PNG 172..197) y se busca el
# texto del HUD por su pareja blanco (231,231,231) + sombra (41,0,0) en
# las filas 175..190 del PNG.  La escena (lineas de la cancha, publico)
# no produce esa sombra, asi que el recuento es limpio.
#
# Uso: python analiza_exps.py [carpeta]   (por defecto la de FL3)
from pathlib import Path
import sys

import numpy as np

DFT = Path(r"K:\Documents\Mesen2\LuaScriptData\fuerza_llam3")


def cargar(f):
    raw = f.read_bytes()
    if len(raw) != 61184 * 4:
        return None
    buf = np.frombuffer(raw, dtype="<u4").reshape(239, 256)
    b = (buf & 0xFF).astype(np.uint8)
    g = ((buf >> 8) & 0xFF).astype(np.uint8)
    r = ((buf >> 16) & 0xFF).astype(np.uint8)
    return np.dstack([r, g, b])[7:231]   # PNG 256x224


def banda_texto(png):
    """Blancos con sombra parejada justo debajo (dx=0,dy=+1), medido
    en filas 174..191 (el texto mide 175..190).  Devuelve
    (n_blancos, n_pares, x0, x1, y0, y1).  El parejo verticales
    blanco->sombra es la firma del texto HUD: lineas de la cancha dan
    blancos sueltos y la escena oscura da sombras sueltas."""
    z = png[174:192]
    bl = (z[:, :, 0] > 200) & (z[:, :, 1] > 200) & (z[:, :, 2] > 200)
    so = ((z[:, :, 0] >= 25) & (z[:, :, 0] <= 60)
          & (z[:, :, 1] <= 35) & (z[:, :, 2] <= 35))
    # sombra en (x,y) con blanco en (x, y-1): recorremos parejas
    parejas = so[1:] & bl[:-1]
    n_b = int(bl.sum())
    n_p = int(parejas.sum())
    if n_p < 6:
        return n_b, n_p, None, None, None, None
    # bbox sobre la mascara combinada del texto
    m = bl.copy()
    m[1:] |= parejas
    m[:-1] |= parejas
    ys, xs = np.where(m)
    return (n_b, n_p, int(xs.min()), int(xs.max()),
            int(ys.min()) + 174, int(ys.max()) + 174)


def main():
    d = Path(sys.argv[1]) if len(sys.argv) > 1 else DFT
    fils = sorted(d.glob("exp*.bin"))
    print("%d volcados" % len(fils))
    print("nom                blan par  x0   x1   y0   y1")
    for f in fils:
        png = cargar(f)
        if png is None:
            print("%-26s (tama~no raro)" % f.name)
            continue
        n_b, n_s, x0, x1, y0, y1 = banda_texto(png)
        if x0 is None:
            print("%-26s %4d %4d  -" % (f.name, n_b, n_s))
        else:
            print("%-26s %4d %4d  %3d  %3d  %3d  %3d" % (f.name, n_b, n_s, x0, x1, y0, y1))


if __name__ == "__main__":
    main()
