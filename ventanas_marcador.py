# -*- coding: utf-8 -*-
# ventanas_marcador.py - Cuando muestra el ROM el overlay del marcador.
#
# Regla de presencia: texto blanco en filas 7..21 con el patron de
# segmentos del marcador (segs=4 o 5 y primera col <= 16, ultima <= 90),
# que es lo que dan "30 / 0" y "40 / 15".  El ruido de escena (camisetas
# del barrido t1701.., cols 0..114) no cumple ultima col <= 90 salvo
# coincidencia, revisable a ojo en la salida.
import numpy as np
from pathlib import Path

from PIL import Image

M7 = Path(r"R:\Documents\Mesen2\LuaScriptData\m7probe")


def segs_columnas(cols):
    segs = []
    for c in cols:
        if segs and c - segs[-1][1] <= 2:
            segs[-1][1] = c
        else:
            segs.append([c, c])
    return segs


def hay_marcador(n):
    a = np.asarray(Image.open(M7 / ("t%05d.png" % n)).convert("RGB"))
    m = (a[:, :, 0] > 200) & (a[:, :, 1] > 200) & (a[:, :, 2] > 200)
    sub = m[7:22, 0:170]
    filas = np.where(sub.any(axis=1))[0]
    if len(filas) == 0 or filas.max() - filas.min() + 1 < 10:
        return None
    cols = list(np.where(sub.any(axis=0))[0])
    segs = segs_columnas(cols)
    x0, x1 = min(cols), max(cols)
    if not (4 <= len(segs) <= 5 and x0 <= 16 and x1 <= 90):
        return None
    return (x0, x1, len(segs))


if __name__ == "__main__":
    pres = {}
    for n in range(1, 2401):
        r = hay_marcador(n)
        if r:
            pres[n] = r
    # tramos contiguos
    tramos = []
    for n in sorted(pres):
        if tramos and n - tramos[-1][1] <= 2:
            tramos[-1][1] = n
        else:
            tramos.append([n, n])
    print("overlay presente en %d frames, %d tramos:" % (len(pres), len(tramos)))
    for a, b in tramos:
        tipos = set(pres[n][2] for n in range(a, b + 1) if n in pres)
        print("  t%05d..t%05d  (%3d frames = %.1f s)  segs=%s"
              % (a, b, b - a + 1, (b - a + 1) / 60.0, sorted(tipos)))
