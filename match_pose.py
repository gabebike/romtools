# -*- coding: utf-8 -*-
"""Identifica la pose renderizada correlacionando con las poses fuente.

USO:  python match_pose.py x0 y0 x1 y1 [lado]

Recorta la ventana del frame t_0000.png a 256x224, enmascara los colores
del personaje (union de los colores de las poses fuente de ese lado) y
busca la mejor coincidencia EXACTA de pixeles contra cada pose candidata
del lado, barriendo escala (0.55..1.45) y desplazamiento (x +-8, pies
alineados +-2).  Imprime la puntuacion (fraccion de pixeles de la pose
que coinciden) de cada candidata.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

ANIM = Path(r"R:\Documents\Proyecto predeterminado\romtools"
            r"\salida\anim")
FRAME = Path(r"R:\Documents\Proyecto predeterminado"
             r"\smash-tennis-godot\t_0000.png")
CANDIDATAS = ("7e09ce42c314", "079446f592dc", "31028afacec3",
              "8750db399a1d")


def main():
    x0, y0, x1, y1 = (int(v) for v in sys.argv[1:5])
    doc = json.loads((ANIM / "anim.json").read_text(encoding="utf-8"))
    a = np.asarray(Image.open(FRAME).convert("RGB")
                   .resize((256, 224), Image.NEAREST))
    vent = a[y0:y1, x0:x1].astype(np.int16)
    # colores del personaje: union de todas las poses candidatas
    paletas = []
    for h in CANDIDATAS:
        p = doc["poses"].get(h)
        if p is None:
            print("no existe:", h)
            continue
        pa = np.asarray(Image.open(ANIM / p["png"]).convert("RGBA"))
        m = pa[:, :, 3] > 0
        for col in set(map(tuple, pa[m][:, :3].tolist())):
            paletas.append(np.array(col, np.int16))
    # mascara del sprite en la ventana: pixel == algun color de paleta
    mask = np.zeros(vent.shape[:2], bool)
    for col in paletas:
        mask |= np.all(vent == col, axis=2)
    yy, xx = np.where(mask)
    if len(yy) == 0:
        print("sin sprite en la ventana")
        return
    by0, by1, bx0, bx1 = yy.min(), yy.max() + 1, xx.min(), xx.max() + 1
    print("bbox sprite: x %d..%d  y %d..%d  (%dx%d)"
          % (bx0 + x0, bx1 + x0, by0 + y0, by1 + y0, bx1 - bx0,
             by1 - by0))
    for h in CANDIDATAS:
        p = doc["poses"].get(h)
        if p is None:
            continue
        pa = np.asarray(Image.open(ANIM / p["png"]).convert("RGBA"))
        opa = pa[:, :, 3] > 0
        rgb = pa[:, :, :3].astype(np.int16)
        best = 0.0
        best_d = None
        ph, pw = pa.shape[:2]
        for esc10 in range(55, 146, 2):
            esc = esc10 / 100.0
            w2, h2 = max(2, int(round(pw * esc))), \
                max(2, int(round(ph * esc)))
            pr = np.asarray(Image.fromarray(pa).resize((w2, h2),
                                                       Image.NEAREST))
            opr = pr[:, :, 3] > 0
            rgbr = pr[:, :, :3].astype(np.int16)
            for dx in range(-8, 9):
                for dy in range(-2, 3):
                    ox, oy = bx0 + dx, by1 - h2 + dy
                    if ox < 0 or oy < 0 or oy + h2 > vent.shape[0] \
                            or ox + w2 > vent.shape[1]:
                        continue
                    sub = vent[oy:oy + h2, ox:ox + w2]
                    ig = np.all(sub == rgbr, axis=2) & opr
                    sc = ig.sum() / max(1, opr.sum())
                    if sc > best:
                        best = sc
                        best_d = (esc, dx, dy)
        print("  %-14s %s  mejor: %.3f  (esc=%.2f dx=%+d dy=%+d)"
              % (h[:8], p.get("lado", "?"), best,
                 best_d[0], best_d[1], best_d[2]))


if __name__ == "__main__":
    import sys
    main()
