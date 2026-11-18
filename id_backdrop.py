# -*- coding: utf-8 -*-
"""Identifica el backdrop del demo (buf_*.png de fl15) por paleta.

USO:  python id_backdrop.py

Compara la paleta de la franja de muro/fondo superior (x110..256, y0..48,
sin HUD) de varios buf contra la paleta de cada assets/fondos/muro_*.png del
clon: solape de colores exactos + distancia media del CIE76 en RGB.
"""
from pathlib import Path

import numpy as np
from PIL import Image

FU = Path(r"R:\Documents\Mesen2\LuaScriptData\fl15_pantalla\png")
CLON = Path(r"R:\Documents\Proyecto predeterminado\smash-tennis-godot"
            r"\assets\fondos")

bufs = ["buf_4840", "buf_4896", "buf_5056", "buf_5808", "buf_6128",
        "buf_6272", "buf_7264", "buf_7488"]
muestras = []
for n in bufs:
    a = np.asarray(Image.open(FU / (n + ".png")).convert("RGB"))
    muestras.append(a[0:48, 110:256].reshape(-1, 3))
demo = np.vstack(muestras)
set_demo = set(map(tuple, demo.tolist()))
print("colores distintos en la franja del demo:", len(set_demo))

for p in sorted(CLON.glob("muro_*.png")):
    b = np.asarray(Image.open(p).convert("RGB")).reshape(-1, 3)
    set_m = set(map(tuple, b.tolist()))
    inter = len(set_demo & set_m)
    union = len(set_demo | set_m)
    # distancia media del color del demo al mas cercano del muro (muestra)
    idx = np.random.default_rng(0).choice(len(demo), min(800, len(demo)),
                                          replace=False)
    samp = demo[idx].astype(int)
    dists = []
    m_arr = np.array(list(set_m), dtype=int)
    for px in samp:
        dists.append(np.min(np.sum((m_arr - px) ** 2, axis=1)))
    print("%-22s solape %3d/%3d = %3d%%   dist_media %.0f"
          % (p.stem, inter, union, 100 * inter / union,
             float(np.mean(dists))))
