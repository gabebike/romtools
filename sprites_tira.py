"""sprites_tira.py - LAS POSES DEL GOLPE, SPRITE A SPRITE, PIXEL A PIXEL.

`swing_timing.py` dice QUE pasa en cada frame (el ancho de la caja cambia de
11 a 26 px justo antes del contacto, y a bucear pasa de 21 a 40) y
`swing_strip.py` lo enseña con el recorte crudo.  Este va un paso mas y saca
el SPRITE PROPIAMENTE DICHOS, con alfa, que es lo que sirve como asset:

    1. fondo estatico por mediana de los frames de igual paneo, con los
       candidatos que tienen algo encima de la caja descartados
       (`sprites_fondo.fondo_de`);
    2. mascara = lo que difiere del fondo;
    3. se corta por debajo de los pies: lo que hay ahi es LA SOMBRA, que en
       el ROM es el objeto obj9 y va aparte;
    4. cada pose se pega en una celda fija ANCLADA EN LOS PIES, para que en
       la tira lo que se vea moverse sea el cuerpo y no su traslacion.

Salida: salida/poses_<sec><frame>.png por golpe y salida/poses_todos.png.

Lo que NO es: la posicion exacta de los tiles en VRAM.  Para eso hace falta
volcar OAM+VRAM+CGRAM frame a frame desde Mesen2 (pendiente).  Lo que si es:
el pixel tal cual se pinta en pantalla.
"""

from __future__ import annotations

import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import hitbox as H                               # noqa: E402
import sprites_fondo as SF                       # noqa: E402

ANTES, DESPUES = 8, 16
CELDA_W, CELDA_H = 64, 64
PIES_Y = CELDA_H - 6
ESC = 3


def sprite_de(sec: str, f: int, lado: int, meta) -> tuple:
    """(mascara, caja, rgb) del jugador `lado` en ese frame, o (None, ...)."""
    rgb = np.asarray(Image.open(
        os.path.join(H.M7, f"{sec}{f:05d}.png")).convert("RGB"))
    caja = SF.cajas_de(sec, f - 1)[0 if lado == 0 else 1]
    if caja is None:
        return None, None, rgb
    x0, y0, x1, y1 = caja
    region = SF._margen(caja)
    med, _n2, _al, _malos = SF.fondo_de(sec, f, meta, region)
    if med is None:
        return None, caja, rgb
    mask = np.abs(rgb.astype(np.int16) - med).max(axis=2) > SF.UMBRAL
    # la sombra es el objeto obj9 del ROM: se corta todo lo que quede por
    # debajo del pie del jugador, que es el borde inferior de su caja
    mask[y1 + 1:, :] = False
    return mask, caja, rgb


def celda(mask, caja, rgb, rel, w_px) -> Image.Image:
    """Una celda fija con el sprite clavado en los pies."""
    base = Image.new("RGB", (CELDA_W, CELDA_H), (24, 24, 32))
    d = ImageDraw.Draw(base)
    d.line([(0, PIES_Y), (CELDA_W, PIES_Y)], fill=(60, 60, 70))
    d.text((2, 2), f"{rel:+d}", fill=(255, 255, 255))
    d.text((2, 12), f"w{w_px}", fill=(150, 210, 255))
    if rel == 0:
        d.rectangle([0, 0, CELDA_W - 1, CELDA_H - 1],
                    outline=(255, 0, 0), width=2)
    if mask is None:
        d.text((4, 30), "sin dato", fill=(200, 80, 80))
        return base

    x0, y0, x1, y1 = caja
    cx, cy = (x0 + x1) // 2, y1           # centro de los pies
    # (X, Y) de la celda  ->  (cx - CELDA_W/2 + X, cy - PIES_Y + Y) en pantalla
    ix0, iy0 = cx - CELDA_W // 2, cy - PIES_Y
    cx0, cy0 = max(0, ix0), max(0, iy0)
    cx1, cy1 = min(256, ix0 + CELDA_W), min(224, iy0 + CELDA_H)
    if cx1 <= cx0 or cy1 <= cy0:
        return base
    rgba = np.dstack([rgb, (mask * 255).astype(np.uint8)])
    trozo = Image.fromarray(rgba[cy0:cy1, cx0:cx1])
    base.paste(trozo, (cx0 - ix0, cy0 - iy0), trozo)
    return base


def main(peticiones) -> None:
    cachos = []
    for p in peticiones:
        cab = p.split(":")[0]
        sec, fc = cab[0], int(cab[1:])
        lado = int(p.split(":")[1]) if ":" in p else SF.lado_contacto(sec, fc)
        meta = SF.cargar(sec)
        print(f"\n=== poses de {sec}{fc}  lado {lado} ===")
        celdas, anchos = [], []
        for f in range(fc - ANTES, fc + DESPUES + 1):
            mask, caja, rgb = sprite_de(sec, f, lado, meta)
            if caja is None:
                anchos.append(-1)
            else:
                anchos.append(caja[2] - caja[0])
            celdas.append(celda(mask, caja, rgb, f - fc, anchos[-1]))
        # dos filas
        por_fila = (len(celdas) + 1) // 2
        filas_n = (len(celdas) + por_fila - 1) // por_fila
        lam = Image.new("RGB",
                        (CELDA_W * por_fila, (CELDA_H + 14) * filas_n),
                        (0, 0, 0))
        for i, c in enumerate(celdas):
            lam.paste(c, ((i % por_fila) * CELDA_W,
                          (i // por_fila) * (CELDA_H + 14)))
        dl = ImageDraw.Draw(lam)
        for fy in range(1, filas_n):
            dl.line([(0, (CELDA_H + 14) * fy - 2),
                     (lam.width, (CELDA_H + 14) * fy - 2)], fill=(50, 50, 60))
        dl.text((4, (CELDA_H + 14) * filas_n - 12),
                f"poses {sec}{fc}  lado {lado}  "
                f"ancho de caja por frame: {anchos}", fill=(255, 255, 0))
        lam = lam.resize((lam.width * ESC, lam.height * ESC), Image.NEAREST)
        out = os.path.join(H.SALIDA, f"poses_{sec}{fc}.png")
        lam.save(out)
        print(f"  {out}  ({lam.width}x{lam.height})  ancho {anchos}")
        cachos.append(lam)

    if cachos:
        W = max(c.width for c in cachos)
        Hh = sum(c.height for c in cachos)
        todo = Image.new("RGB", (W, Hh), (0, 0, 0))
        y = 0
        for c in cachos:
            todo.paste(c, (0, y))
            y += c.height
        out = os.path.join(H.SALIDA, "poses_todos.png")
        todo.save(out)
        print(f"\n  {out}  ({W}x{Hh})")


if __name__ == "__main__":
    main(sys.argv[1:] or ["t500", "q328", "t943", "t1356"])
