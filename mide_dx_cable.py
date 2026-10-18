# -*- coding: utf-8 -*-
"""Pan_x de los buf por el CABLE y el POSTE de la banda (hitos exactos).

La textura banda_estadio.png tiene el poste en columnas 8..9 y el cable
blanco de 10 a 245, y se pinta en pantalla en x = pan_x - 1.  Luego:

    poste visible  ->  pan_x = columna_poste_izq - 7
    cable recortado a la izquierda ->  pan_x = fin_del_cable - 244

USO:  python mide_dx_cable.py
"""
from pathlib import Path

import numpy as np
from PIL import Image

FU = Path(r"K:\Documents\Mesen2\LuaScriptData\fl15_pantalla\png")

# fila del cable: verde damero (fila 104+dy) - 1
VERDE = (0, 156, 41)
BLANCO = (255, 255, 255)


def dy_de_verde(a):
    v = np.all(a == VERDE, axis=2)
    cuenta = v[:, 4:252].sum(axis=1)
    filas = np.where(cuenta > 50)[0]
    if not len(filas):
        return None
    return int(filas.min()) - 104


POSTES = ((90, 49, 0), (140, 99, 49), (156, 115, 66), (82, 41, 0),
          (173, 140, 66), (132, 99, 49))


def cable_poste(a, y_cable, y_ini, y_fin):
    """poste izq (primer pardo de la banda en x<60, mirando TODAS las filas),
    y principio/fin del run blanco del cable."""
    postes = []
    for y in range(y_ini, y_fin + 1):
        for x in range(1, 60):
            if tuple(int(v) for v in a[y, x]) in POSTES:
                postes.append(x)
                break
    m = np.all(a[y_cable] >= 248, axis=1)
    idx = np.where(m)[0]
    fin = int(idx.max()) if len(idx) else None
    ini = int(idx.min()) if len(idx) else None
    return (min(postes) if postes else None), ini, fin


for p in sorted(FU.glob("buf_*.png")):
    a = np.asarray(Image.open(p).convert("RGB"))
    dy = dy_de_verde(a)
    if dy is None:
        print("%-12s sin damero verde" % p.stem)
        continue
    y_cable = 103 + dy
    post, ini, fin = cable_poste(a, y_cable, 104 + dy, 117 + dy)
    cands = []
    if post is not None:
        cands.append(("poste", post - 7))
    if ini:
        cands.append(("cable_ini", ini - 9))
    if fin is not None and fin < 255:
        cands.append(("cable_fin", fin - 244))
    pxs = {}
    for k, v in cands:
        pxs.setdefault(v, []).append(k)
    txt = "  ".join("%s=%+d" % (k, v) for k, v in cands)
    print("%-12s dy%+3d  %-40s -> dx %s"
          % (p.stem, dy, txt,
             " y ".join("%+d(%s)" % (k, "/".join(v))
                        for k, v in pxs.items()) if pxs else "?"))
