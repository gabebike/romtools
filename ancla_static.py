# -*- coding: utf-8 -*-
"""Ancla K del sprite estatico de Godot, medido contra el OAM de pantalla6.

Godot dibuja el sprite estatico CENTRADO en pr.x (ox = pr.x - w/2).  Para
colocar las poses del atlas en el mismo sitio que el ROM hay que saber que
significa pr.x en coordenadas de ROM:

    K = centro del dibujo estatico - x_piernas        (pixeles nativos)

con la MISMA regla de x_piernas que anim_acciones (mediana de las teselas
con y >= y1-8).  Luego en Godot:  x0_pose = pr.x + esc * (dx_pose - K).

K se mide en pantalla6_f1 + oam6_f1.bin, los mismos datos con los que
extraer_sprites.py extrajo jugador_cerca.png / jugador_lejos.png (el group
GRUPOS y la funcion pintar se reutilizan tal cual).
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import sprites_rom as SR  # noqa: E402
import extraer_sprites as ES  # noqa: E402

GRUPO_LADO = {"cerca": "jugador_cerca", "lejos": "jugador_lejos"}


def _datos():
    oam, cgram, vram = SR.leer_datos()
    ruta = ES.DATOS / "oam6_f1.bin"
    if ruta.exists():
        oam = ruta.read_bytes()
    return SR.objetos(oam), cgram, vram


def _medir_lado(objs, cgram, vram, nombre):
    """(caja, x_piernas, K) de un grupo de la OAM, con la regla del proyecto."""
    indices = ES.GRUPOS[nombre]
    visto = np.zeros((224, 256), dtype=bool)
    for i in indices:
        o = objs[i]
        if not (o["x"] or o["y"] or o["attr"]) or o["y"] >= 224:
            continue
        _a, m = ES.pintar(o, cgram, vram)
        visto |= m
    if not visto.any():
        return None
    ys, xs = np.nonzero(visto)
    x0, x1 = int(xs.min()), int(xs.max())
    y0, y1 = int(ys.min()), int(ys.max())
    bajos = []
    for i in indices:
        o = objs[i]
        if not (o["x"] or o["y"] or o["attr"]) or o["y"] >= 224:
            continue
        if o["y"] >= y1 - 8:
            ox = (o["x"] - 512 if o["x"] >= 256 else o["x"])
            bajos.append((i, ox))
    xp = float(np.median([b[1] for b in bajos]))
    return (x0, y0, x1, y1), xp, (x0 + x1) / 2.0 - xp, [b[0] for b in bajos]


def anclas():
    """{'cerca': K, 'lejos': K} en pixeles nativos."""
    objs, cgram, vram = _datos()
    out = {}
    for lado, nombre in GRUPO_LADO.items():
        r = _medir_lado(objs, cgram, vram, nombre)
        out[lado] = r[2] if r else None           # r = (caja, xp, K, bajos)
    return out


def main():
    objs, cgram, vram = _datos()
    for lado, nombre in GRUPO_LADO.items():
        r = _medir_lado(objs, cgram, vram, nombre)
        if r is None:
            print("%s: vacio" % nombre)
            continue
        (x0, y0, x1, y1), xp, k, bajos = r
        print("%-14s caja x%d-%d y%d-%d (%dx%d)  piernas idx=%s  "
              "x_piernas=%.1f  K=%.1f" %
              (nombre, x0, x1, y0, y1, x1 - x0 + 1, y1 - y0 + 1,
               bajos, xp, k))
        from PIL import Image
        png = ES.GODOT / ("%s.png" % nombre)
        if png.exists():
            with Image.open(png) as im:
                print("    PNG Godot: %dx%d" % im.size)


if __name__ == "__main__":
    main()
