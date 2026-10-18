# -*- coding: utf-8 -*-
"""Coteja a los jueces del ESTADIO renderizados por el CLON contra el ROM.

USO:  python compara_juezes.py

Dos capturas del clon con --panfuerza clavando la camara en el pan del buf
correspondiente:

  ej_*.png  pan (-23, 0) = pan de buf_7264 -> arbitro (mundo 251,68)
            region pantalla (228,68)-(243,121)  vs salida/arbitro_demo_crop.png
  lj_*.png  pan (20, 2)  = pan de buf_6128 -> juez izquierdo (mundo -7,94)
            region pantalla (13,96)-(25,123)    vs salida/juez_izq_demo_crop.png

El recorte del ROM guarda en RGB los colores originales (el fondo de la
silla/suelo queda con alfa 0), asi que se comparan los tres canales en TODA
la caja: lo opaco mide al sprite y lo transparente, que el suelo del clon
pille las mismas celdas de mundo que el del ROM.
"""
from pathlib import Path

import numpy as np
from PIL import Image

GRABS = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode")
SALIDA = Path(r"K:\Documents\Proyecto predeterminado\romtools\salida")

CASOS = [
    ("arbitro", "ej_", (228, 68, 243, 121), SALIDA / "arbitro_demo_crop.png"),
    ("juez_izq", "lj_", (13, 96, 25, 123), SALIDA / "juez_izq_demo_crop.png"),
]

for nombre, pref, (x0, y0, x1, y1), ruta in CASOS:
    rom = np.asarray(Image.open(ruta).convert("RGBA"))
    caja = (x1 - x0, y1 - y0)
    assert (rom.shape[1], rom.shape[0]) == caja, \
        "%s: la caja no mide lo que el recorte (%s vs %s)" % (
            nombre, caja, (rom.shape[1], rom.shape[0]))
    mejor = None
    for g in sorted(GRABS.glob(pref + "*.png")):
        a = np.asarray(Image.open(g).convert("RGB").resize((256, 224),
                                                           Image.NEAREST))
        sub = a[y0:y1, x0:x1]
        iguales = np.all(sub == rom[:, :, :3], axis=2)
        pct = 100.0 * iguales.mean()
        if mejor is None or pct > mejor[1]:
            mejor = (g.name, pct, iguales, sub)
    nom, pct, ig, sub = mejor
    op = rom[:, :, 3] == 255
    print("%-10s mejor frame %s: %d/%d = %.1f%%  (opaco %d/%d = %.1f%%, "
          "suelo %d/%d = %.1f%%)"
          % (nombre, nom, int(ig.sum()), ig.size, pct,
             int((ig & op).sum()), int(op.sum()),
             100.0 * (ig & op).sum() / max(1, op.sum()),
             int((ig & ~op).sum()), int((~op).sum()),
             100.0 * (ig & ~op).sum() / max(1, (~op).sum())))
    mal = np.argwhere(~ig)
    if len(mal):
        print("   primeros fallos (y,x) color_rom color_clon:")
        for yy, xx in mal[:12]:
            print("     (%2d,%2d)  %s  %s"
                  % (yy, xx, tuple(rom[yy, xx, :3]), tuple(sub[yy, xx])))
