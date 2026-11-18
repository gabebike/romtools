#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
compara_menus.py - Coteja las pantallas del menu del CLON contra las del ROM.

El clon captura a 896x672 (ventana); para volver al lienzo de 256x224 se
muestrea el centro de cada pixel (3,5x horizontal, 3,0x vertical) buscando el
mejor desfase dx,dy en [-2,2], porque 3,5 no es entero. Las referencias hi-res
(512x448) se bajan a 256x224 tomando un pixel de cada dos.

Metricas:
  exactos  = pixeles distintos
  tol      = % de pixeles con diferencia <= 16 por canal (para las pantallas
             hi-res, que el clon dibuja con filtro lineal: ahi NO puede haber
             igualdad pixel a pixel, se mide el parecido)
"""
import os

import cv2
import numpy as np

G = r"C:\Users\gab3\AppData\Local\Temp\opencode\gameplay"
R = r"R:\Documents\Mesen2\LuaScriptData"
SALIDA = G

PARES = [
    ("TITULO", os.path.join(R, "titul", "titulo.png"), False),
    ("MENU", os.path.join(R, "spc_navega", "001_f00779.png"), False),
    ("GAME", os.path.join(R, "spc_menus", "001_f01149.png"), True),
    # PLAYER: el clon dibuja el estado ENCENDIDO (etiqueta 1P naranja +
    # barra solida), que es lo que muestra navega006; menus003 es la fase
    # apagada del parpadeo (base sin etiqueta)
    ("PLAYER", os.path.join(R, "spc_navega", "006_f01399.png"), True),
    # PLAYERB: etapa B tras el primer START = barra congelada + bloque 2
    ("PLAYERB", os.path.join(R, "spc_menus", "004_f02199.png"), True),
    ("COURT", os.path.join(R, "spc_menus", "005_f02549.png"), True),
    ("SET", os.path.join(R, "spc_menus", "006_f02899.png"), True),
]


def down256(img, dx, dy):
    xs = np.clip((np.arange(256) * 3.5 + 1.75).astype(int) + dx, 0, 895)
    ys = np.clip((np.arange(224) * 3.0 + 1.5).astype(int) + dy, 0, 671)
    return img[np.ix_(ys, xs)]


def halve(img):
    return img[0::2, 0::2]


def main():
    print("%-7s %8s %8s %6s  %s" % ("pantalla", "exactos", "tol<=16",
                                    "dx,dy", "fuente"))
    for nom, ref, es512 in PARES:
        cap = cv2.imread(os.path.join(G, "cap_%s.png" % nom))
        if cap is None:
            print("%-7s FALTA la captura" % nom)
            continue
        r = cv2.imread(ref)
        if es512:
            r = halve(r)
        mejor = None
        mejor_c = None
        for ddx in range(-2, 3):
            for ddy in range(-2, 3):
                c = down256(cap, ddx, ddy)
                d = int(np.sum(np.any(c != r, axis=2)))
                if mejor is None or d < mejor:
                    mejor, mejor_c = d, (ddx, ddy, c)
        ddx, ddy, c = mejor_c
        dif = np.abs(c.astype(int) - r.astype(int)).max(axis=2)
        tol = 100.0 * float(np.sum(dif <= 16)) / dif.size
        print("%-7s %8d %7.2f%%  %d,%d  %s"
              % (nom, mejor, tol, ddx, ddy,
                 "512->256" if es512 else "256"))
        # lado a lado: ROM a la izquierda, clon a la derecha
        lado = np.hstack([r, np.full((224, 4, 3), 255, np.uint8), c])
        cv2.imwrite(os.path.join(SALIDA, "cmp_%s.png" % nom), lado)


if __name__ == "__main__":
    main()
