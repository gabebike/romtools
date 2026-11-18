# -*- coding: utf-8 -*-
"""Especifica la PISTA del ESTADIO en el ROM: borde del suelo de fuera,
lineas verticales (dobles/simples) y horizontales, todo a coordenadas de
MUNDO con los paneos medidos por cable.

USO:  python mide_pista_estadio.py

Salida: tablas por fila con (a) primer/nober ultimo px marron de fuera,
(b) runs blancos, y al final el ajuste de cada familia vertical.
"""
from pathlib import Path

import numpy as np
from PIL import Image

FU = Path(r"R:\Documents\Mesen2\LuaScriptData\fl15_pantalla\png")

# suelo de fuera del estadio (checker medido)
FUERA = [(165, 115, 90), (173, 140, 115)]
PANES = {  # dx, dy medidos por cable/damero
    "buf_6128": (20, 2),
    "buf_7264": (-23, 0),
    "buf_4960": (5, 0),
}


def es_fuera(a):
    m = np.zeros(a.shape[:2], bool)
    for c in FUERA:
        m |= np.all(a == c, axis=2)
    return m


def blancos(a, y):
    m = np.all(a[y] >= 248, axis=1)
    idx = np.where(m)[0]
    runs = []
    if len(idx):
        ini = prev = idx[0]
        for i in idx[1:]:
            if i == prev + 1:
                prev = i
            else:
                runs.append((int(ini), int(prev)))
                ini = prev = i
        runs.append((int(ini), int(prev)))
    return runs


for nombre in ("buf_6128", "buf_7264", "buf_4960"):
    dx, dy = PANES[nombre]
    a = np.asarray(Image.open(FU / (nombre + ".png")).convert("RGB"))
    fuera = es_fuera(a)
    print("== %s  pan (%+d,%+d) ==" % (nombre, dx, dy))
    # borde izquierdo/derecho del suelo de fuera por fila (zona de pista)
    print(" fila  mundo   izq_fuera  der_fuera   blancos")
    for y in range(48, 210, 4):
        f = fuera[y]
        # primer y ultimo px NO-marron del tramo central (hay marron en la
        # grada de arriba; aqui ya estamos en filas de pista)
        nof = np.where(~f[0:256])[0]
        # el suelo de fuera es lo marron pegado a los bordes: primer px
        # marron desde cada lado dentro de la franja
        donde = np.where(f[0:256])[0]
        iz = donde.min() if len(donde) else None
        der = donde.max() if len(donde) else None
        # solo cuenta el marron CONTIGUO al borde
        iz = None
        for x in range(256):
            if f[x]:
                iz = x
                break
        der = None
        for x in range(255, -1, -1):
            if f[x]:
                der = x
                break
        # descarta si el marron del borde es en realidad el publico/muro
        w = blancos(a, y)
        w2 = [r for r in w if r[1] - r[0] >= 1]
        print("%5d  %+5d    %s       %s      %s"
              % (y, y - dy, iz, der, w2[:4]))
    print()
