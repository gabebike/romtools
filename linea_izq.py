# -*- coding: utf-8 -*-
"""Localiza la linea de dobles IZQUIERDA por fila (blanco de 2 px) en dos
frames con la MISMA pista, y de ahi el pan relativo de uno contra otro.

USO:  python linea_izq.py

El clon lj_0000.png esta clavado en pan (20,2); buf_6128.png es el ROM.
La linea izquierda en el ROM de la pista cae en (fila 48) x30 ... (fila 197)
x15, proyectada; la columna de la linea en pantalla = proyeccion + pan_x.
"""
from pathlib import Path

import numpy as np
from PIL import Image

FU = Path(r"K:\Documents\Mesen2\LuaScriptData\fl15_pantalla\png")
CL = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode")


def blanco(a, x0=0, x1=256):
    """mascara de blancos (250+ en los tres canales)."""
    m = np.all(a >= 248, axis=2)
    return m[:, x0:x1]


def buscar_linea(a, filas, x0, x1):
    """por fila, la primera run blanca de >=1 px (el lateral es de 2 px)."""
    out = {}
    m = blanco(a, x0, x1)
    for y in filas:
        row = m[y]
        idx = np.where(row)[0]
        runs = []
        if len(idx):
            ini = prev = idx[0]
            for i in idx[1:]:
                if i == prev + 1:
                    prev = i
                else:
                    runs.append((ini, prev))
                    ini = prev = i
            runs.append((ini, prev))
        out[y] = [(int(a0 + x0), int(b0 + x0)) for a0, b0 in runs
                  if b0 - a0 >= 0]
    return out


rom = np.asarray(Image.open(FU / "buf_6128.png").convert("RGB"))
cln = np.asarray(Image.open(CL / "lj_0000.png").convert("RGB")
                 .resize((256, 224), Image.NEAREST))

filas = [55, 60, 65, 70, 75, 80, 90, 95, 100,
         130, 140, 150, 160, 170, 180, 190, 200]
r_rom = buscar_linea(rom, filas, 0, 130)
r_cln = buscar_linea(cln, filas, 0, 130)
print("fila   ROM runs(x0..x1)      CLON(pan 20) runs")
for y in filas:
    print("%4d   %-20s  %s"
          % (y, r_rom[y][:2], r_cln[y][:2]))

# desplazamiento medio de la PRIMERA run (la linea izquierda)
ds = []
for y in filas:
    if r_rom[y] and r_cln[y]:
        ds.append(r_rom[y][0][0] - r_cln[y][0][0])
if ds:
    print("delta (ROM - CLON) por fila:", ds)
    print("delta medio = %+.1f -> pan_x(ROM) = %+0.1f"
          % (np.mean(ds), 20 + np.mean(ds)))
