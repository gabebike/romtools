# -*- coding: utf-8 -*-
# inventaria_textos.py - Que textos dibuja el HUD del ROM en el probe.
#
# Dos capas, medidas por donde caen:
#   * Marcador: filas 7..21, cols 0..160 (blanco 231,231,231 con sombra
#     41,0,0), texto alineado a la izquierda en la col 12.
#   * Llamada: filas 172..196, centrada (~128), con subrayada propia.
# Agrupa por el patron de columnas ocupadas (mismo texto = mismo patron)
# y guarda un recorte ampliado de un frame representante de cada grupo.
import numpy as np
from collections import defaultdict
from pathlib import Path

from PIL import Image

M7 = Path(r"R:\Documents\Mesen2\LuaScriptData\m7probe")
OUT = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode")

BLANCO = (231, 231, 231)


def mascara(a):
    return (a[:, :, 0] > 200) & (a[:, :, 1] > 200) & (a[:, :, 2] > 200)


def grupos_columnas(cols):
    """cols = lista ordenada de columnas con texto -> segmentos contiguos."""
    segs = []
    for c in cols:
        if segs and c - segs[-1][1] <= 2:
            segs[-1][1] = c
        else:
            segs.append([c, c])
    return [tuple(s) for s in segs]


def scan(titulo, y0, y1, x0, x1, min_filas):
    grupos = defaultdict(list)
    for n in range(1, 2401):
        a = np.asarray(Image.open(M7 / ("t%05d.png" % n)).convert("RGB"))
        m = mascara(a)
        sub = m[y0:y1, x0:x1]
        filas = np.where(sub.any(axis=1))[0]
        if len(filas) == 0:
            continue
        alto = filas.max() - filas.min() + 1
        if alto < min_filas:
            continue
        cols = np.where(sub.any(axis=0))[0]
        segs = grupos_columnas(list(cols + x0))
        ancho_patron = tuple((s[1] - s[0], s[0] - x0) for s in segs)
        grupos[ancho_patron].append((n, int(filas.min() + y0), int(filas.max() + y0),
                                     int(cols.min() + x0), int(cols.max() + x0)))
    print("== %s: %d textos distintos ==" % (titulo, len(grupos)))
    orden = sorted(grupos.items(), key=lambda kv: -len(kv[1]))
    for i, (pat, frames) in enumerate(orden):
        n, y0f, y1f, x0f, x1f = frames[0]
        print("  grupo %2d: %3d frames  ej. t%05d  filas %d..%d cols %d..%d  segs=%d"
              % (i, len(frames), n, y0f, y1f, x0f, x1f, len(pat)))
        # recorte ampliado del representante
        im = Image.open(M7 / ("t%05d.png" % n)).convert("RGB")
        caja = (max(0, x0f - 4), max(0, y0f - 3), min(256, x1f + 5), min(224, y1f + 12))
        rec = im.crop(caja)
        esc = 5
        rec = rec.resize((rec.width * esc, rec.height * esc), Image.NEAREST)
        rec.save(OUT / ("texto_%s_g%02d_t%05d.png" % (titulo, i, n)))
    return grupos


if __name__ == "__main__":
    scan("marcador", 7, 22, 0, 170, 10)
    scan("llamada", 172, 197, 0, 256, 10)
