# -*- coding: utf-8 -*-
"""Test cuantitativo: ¿qué vista tiene el sprite renderizado?

USO:  python test_vista.py

Para el frame t_0000 (PUNTO, f855): recorta la ventana de cada jugador a
escala 256x224, localiza la camiseta roja (bbox = torso) y cuenta pixeles
ROJOS en la banda de la cabeza (por encima del torso).  La vista frontal
tiene la MASCARA ROJA en los ojos (rojo tambien arriba); la de espaldas
solo tiene rojo en la camiseta.

Comprueba el metodo con las poses fuente (cerca=espaldas, lejos=cara).
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

PROY = Path(r"R:\Documents\Proyecto predeterminado"
            r"\smash-tennis-godot")
ANIM = Path(r"R:\Documents\Proyecto predeterminado\romtools"
            r"\salida\anim")
FRAME = PROY / "t_0000.png"


def cargar_pose(h):
    doc = json.loads((ANIM / "anim.json").read_text(encoding="utf-8"))
    p = doc["poses"][h]
    a = np.asarray(Image.open(ANIM / p["png"]).convert("RGBA"))
    return a


def colores_jugador(a):
    """(rgba sin alfa=0) unicos del sprite."""
    m = a[:, :, 3] > 0
    return a[m]


def rojo_mask(a):
    """pixels rojos de camiseta/mascara (rojo puro dominante)."""
    return (a[:, :, 3] > 0) & (a[:, :, 0] > 150) & (a[:, :, 1] < 90) \
        & (a[:, :, 2] < 90)


def analisis_sprite(a, nombre):
    """a = RGBA del sprite. Imprime bbox y rojos en la cabeza."""
    rm = rojo_mask(a)
    ys, xs = np.where(rm)
    if len(ys) == 0:
        print("%-28s SIN ROJO" % nombre)
        return
    y0, y1 = ys.min(), ys.max()
    # banda de cabeza: desde el bbox total hasta el primer rojo
    m = a[:, :, 3] > 0
    yy, _ = np.where(m)
    top = yy.min()
    cabeza = a[top:y0 + 1]
    rc = rojo_mask(cabeza).sum()
    print("%-28s torso rojo: filas %d..%d | rojos en cabeza (fila %d..%d):"
          " %d" % (nombre, y0, y1, top, y0, rc))


def main():
    # metodo: poses fuente como referencia
    for h, nom in (("7e09ce42c314", "FUENTE cerca (espaldas)"),
                   ("31028afacec3", "FUENTE lejos (cara)")):
        analisis_sprite(cargar_pose(h), nom)
    # frame renderizado, ventana de cada jugador (256x224)
    a = np.asarray(Image.open(FRAME).convert("RGB")
                   .resize((256, 224), Image.NEAREST))
    for (x0, y0, x1, y1, nom) in ((163, 124, 203, 172, "RENDER cerca (abajo)"),
                                  (84, 2, 120, 42, "RENDER lejos (arriba)")):
        vent = a[y0:y1, x0:x1]
        # RGBA sintetico: alfa=256 salvo el fondo de pista (57,90,132)
        # y sus moteados y la linea y el texto FAULT: nos quedamos con
        # los colores "de personaje": pelo azul, rojo, piel, blanco, negro
        piel = (vent[:, :, 0] > 180) & (vent[:, :, 1] > 120) \
            & (vent[:, :, 1] < 210)
        rojo = (vent[:, :, 0] > 150) & (vent[:, :, 1] < 90) \
            & (vent[:, :, 2] < 90)
        pelo = (vent[:, :, 2] > 110) & (vent[:, :, 0] < 90) \
            & (vent[:, :, 1] < 110)
        sprite = piel | rojo | pelo
        rgba = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
        rgba[:, :, :3] = vent
        rgba[:, :, 3] = np.where(sprite, 255, 0)
        # recorta al bbox del sprite para que el calculo sea del jugador
        yy, xx = np.where(sprite)
        if len(yy) == 0:
            print("%-28s SIN SPRITE" % nom)
            continue
        ry0, ry1, rx0, rx1 = yy.min(), yy.max() + 1, xx.min(), xx.max() + 1
        rec = rgba[ry0:ry1, rx0:rx1]
        # ojo: sin canal alfa de verdad; reutiliza analisis con la mascara
        rm = rojo_mask(rec)
        ys, _ = np.where(rm)
        if len(ys) == 0:
            print("%-28s bbox %dx%d | SIN ROJO" % (nom, rx1 - rx0,
                                                   ry1 - ry0))
            continue
        ytorso = ys.min()
        rc = rojo_mask(rec[:ytorso + 1]).sum()
        print("%-28s bbox %dx%d | rojo mas alto: fila %d | rojo en "
              "cabeza: %d" % (nom, rx1 - rx0, ry1 - ry0, ytorso, rc))


if __name__ == "__main__":
    main()
