# -*- coding: utf-8 -*-
"""Cosela BANDA ALTA (mundo -42..-1) de una pista desde las capturas de intro
alto de romtools/spc_band_alta.lua, y la deja en assets/fondos/
banda_alta_<backdrop>.png.

Lee ba_k<k>_f<N>_dx<Dx>_dy<Dy>.png, donde dx,dy salen de la ley calibrada
dx=128-hscroll, dy=128-vscroll (la misma de spc_oficiales/m7probe).  Vota por
pixel en 5 BITS (el offset de color math es 0..2 niveles y lo absorbe el voto)
y empaqueta en un lienzo de 512 px (el ancho del mapa BG, que envuelve)
anclado a la columna de mundo -128: igual que exporta_noche.py con la noche.
court_view.gd lo pinta en (pan.x - 128, pan.y - 42) sin sidecar.

FILTRO DE COHERENCIA: en la transicion de entrada el mode 7 ROTA la escena y
el scroll deja de ser paneo puro (la "zona del dip" de m7probe); esos frames
mapped por la ley de paneo puro salen corridos y romperian la costura.  Se
detectan por voto: un frame cuyas filas de banda coinciden poco con el
consenso de los demas se descarta y se recose sin el.

USO:  python cose_banda_alta.py [k]     (por defecto k=1, la estadio)
"""
import os
import re
import sys
from collections import Counter

import numpy as np
from PIL import Image

K = int(sys.argv[1]) if len(sys.argv) > 1 else 1
CARP = r"R:\Documents\Mesen2\LuaScriptData\spc_band_alta"
BACKDROP = {0: "resort", 1: "estadio", 2: "templo", 3: "playa", 4: "montana",
            5: "cesped", 6: "dura", 7: "tierra", 8: "noche"}
SALIDA = r"R:\Documents\Proyecto predeterminado\smash-tennis-godot\assets\fondos"
TEMP = r"C:\Users\gab3\AppData\Local\Temp\opencode"

BANDA_MIN, BANDA_MAX = -42, -1      # filas de mundo de la banda (como la noche)
BANDA_X0_MUNDO = -128               # columna de mundo de la col. 0 del lienzo 512
ALTO = BANDA_MAX - BANDA_MIN + 1    # 42
LIENZO_ANCHO = 512
COINCIDE_MIN = 0.60                 # un frame "coherente" si >=60% px igual al consenso
# El marcador de partido (HUD: "SERVICE", el contador) se superpone ARRIBA de
# la pantalla durante el intro, y las filas-altas de la banda (mundo -42..-35)
# SOLO se capturan a dy alto, justo ahi.  Al coser, esos casi-blancos del HUD
# se votarian en la banda.  Se enmascaran (no votan) en las primeras filas: la
# valla es teal/gris, no casi-blanca, asi que solo se pierde el texto.
HUD_FILAS = 7                      # indices de fila de banda 0..7 (mundo -42..-35)
HUD_BLANCO = 210                   # casi-blanco (los tres canales) = HUD
# El vuelo alto del intro llega a dy+51; por encima (dy~126..128) esta la
# TRANSICION de entrada, donde el mode 7 rota la escena y el scroll ya no es
# paneo puro (la "zona del dip").  Esos frames romperian la costura: se
# descartan por dy antes de votar.
DY_DIP = 55

PAT = re.compile(r"_dx([+-]\d+)_dy([+-]\d+)\.png$")


def c5(c):
    return (int(c[0]) >> 3, int(c[1]) >> 3, int(c[2]) >> 3)


def expand5(t):
    return tuple((min(31, v) << 3) | (min(31, v) >> 2) for v in t)


def cargar_frames():
    frames = []
    for fn in sorted(os.listdir(CARP)):
        m = PAT.search(fn)
        if not m:
            continue
        dx, dy = int(m.group(1)), int(m.group(2))
        if dy > DY_DIP:
            continue          # dip/rotacion de la transicion de entrada
        im = Image.open(os.path.join(CARP, fn)).convert("RGB")
        if im.size != (256, 224):
            # la transicion de entrada a veces captura a 512x448 (mode 7 al
            # doble): no es paneo puro, se salta.
            print("  (salto %s: %sx%s)" % (fn, im.size[0], im.size[1]))
            continue
        a = np.asarray(im).astype(np.int16)
        frames.append((fn, dx, dy, a))
    return frames


def votar(frames, wmin, wmax):
    """vota por pixel (5 bits) la ventana de mundo [wmin..wmax] x [-42..-1]."""
    ancho = wmax - wmin + 1
    votos = [[Counter() for _ in range(ancho)] for _ in range(ALTO)]
    for _, dx, dy, a in frames:
        for wy in range(BANDA_MIN, BANDA_MAX + 1):
            sy = wy + dy
            if sy < 0 or sy > 223:
                continue
            by = wy - BANDA_MIN
            row = votos[by]
            for sx in range(256):
                wx = sx - dx
                if wx < wmin or wx > wmax:
                    continue
                px = a[sy, sx]
                if by <= HUD_FILAS and px[0] >= HUD_BLANCO and \
                        px[1] >= HUD_BLANCO and px[2] >= HUD_BLANCO:
                    continue          # HUD (marcador): no vota
                row[wx - wmin][c5(px)] += 1
    rgb = np.zeros((ALTO, ancho, 3), dtype=np.uint8)
    alpha = np.zeros((ALTO, ancho), dtype=np.uint8)
    faltan = 0
    for y in range(ALTO):
        for x in range(ancho):
            c = votos[y][x]
            if not c:
                faltan += 1
                continue
            rgb[y, x] = expand5(c.most_common(1)[0][0])
            alpha[y, x] = 255
    return rgb, alpha, faltan


def pack5(c):
    """empaqueta un color RGB en un entero de 15 bits (5 por canal)."""
    return ((int(c[0]) >> 3) << 10) | ((int(c[1]) >> 3) << 5) | (int(c[2]) >> 3)


def consenso_de(rgb, alpha):
    """consenso resuelto -> (enteros 5 bits empaquetados, mascara de dato)."""
    r = (rgb[:, :, 0].astype(np.int32) >> 3)
    g = (rgb[:, :, 1].astype(np.int32) >> 3)
    b = (rgb[:, :, 2].astype(np.int32) >> 3)
    return (r << 10) | (g << 5) | b, alpha > 0


def coincidencia(frame, cons, tiene, wmin, wmax):
    """fraccion de px de BANDA del frame que igualan al consenso (empaquetado)."""
    _, dx, dy, a = frame
    tot = ig = 0
    for wy in range(BANDA_MIN, BANDA_MAX + 1):
        sy = wy + dy
        if sy < 0 or sy > 223:
            continue
        crow = cons[wy - BANDA_MIN]
        ctien = tiene[wy - BANDA_MIN]
        for sx in range(256):
            wx = sx - dx
            if wx < wmin or wx > wmax:
                continue
            if not ctien[wx - wmin]:
                continue          # hueco del consenso: no cuenta
            tot += 1
            if pack5(a[sy, sx]) == crow[wx - wmin]:
                ig += 1
    return (ig / tot) if tot else 1.0


def main():
    frames = cargar_frames()
    print("frames de banda alta (k=%d): %d" % (K, len(frames)))
    if not frames:
        print("no hay frames en", CARP)
        return
    dxs = [f[1] for f in frames]
    dys = [f[2] for f in frames]
    print("dx [%+d,%+d]  dy [%+d,%+d]" % (min(dxs), max(dxs), min(dys), max(dys)))

    # cobertura de columnas de mundo (con margen de 8 como exporta_noche)
    wmin = -max(dxs) - 8
    wmax = 255 - min(dxs) + 8

    # pasada 1: voto con todos; pasada 2: fuera los no coherentes y recoser
    rgb, alpha, faltan = votar(frames, wmin, wmax)
    cons, tiene = consenso_de(rgb, alpha)
    coherentes = []
    bajos = []
    for fr in frames:
        f = coincidencia(fr, cons, tiene, wmin, wmax)
        if f >= COINCIDE_MIN:
            coherentes.append(fr)
        else:
            bajos.append((fr[0], round(f, 3)))
    print("coherentes: %d   descartados (posible rotacion/dip): %d" %
          (len(coherentes), len(bajos)))
    if bajos:
        print("  descartados:", bajos[:12], "..." if len(bajos) > 12 else "")
    if len(coherentes) >= 3 and len(bajos) > 0:
        rgb, alpha, faltan = votar(coherentes, wmin, wmax)
        print("  recosido sin los no coherentes")

    print("faltantes (sin voto): %d de %d" % (faltan, ALTO * (wmax - wmin + 1)))

    # validacion: reconstruir 2 frames coherentes y comparar su banda
    for fr in coherentes[:2]:
        _, dx, dy, a = fr
        malos = tot = 0
        for wy in range(BANDA_MIN, BANDA_MAX + 1):
            sy = wy + dy
            if sy < 0 or sy > 223:
                continue
            for sx in range(256):
                wx = sx - dx
                if wx < wmin or wx > wmax:
                    continue
                if alpha[wy - BANDA_MIN, wx - wmin] == 0:
                    continue
                tot += 1
                if tuple(int(v) for v in rgb[wy - BANDA_MIN, wx - wmin]) != \
                        tuple(int(v) for v in a[sy, sx]):
                    malos += 1
        print("validacion vs %s (dx=%+d dy=%+d): %d px, %d malos (%.1f%% ok)" %
              (fr[0], dx, dy, tot, malos, 100.0 * (tot - malos) / max(1, tot)))

    # empaquetar en el lienzo 512 anclado a mundo -128 (recortando lo que se
    # salga: el lienzo cubre mundo -128..383, y los frames de dx extremo
    # pueden empujar la cobertura un poco mas alla).
    lienzo = np.zeros((ALTO, LIENZO_ANCHO, 4), dtype=np.uint8)
    col = wmin - BANDA_X0_MUNDO
    c0 = max(0, col)
    c1 = min(LIENZO_ANCHO, wmax - BANDA_X0_MUNDO + 1)
    if c1 > c0:
        s0 = c0 - col
        lienzo[:, c0:c1] = np.dstack([rgb[:, s0:s0 + (c1 - c0)],
                                      alpha[:, s0:s0 + (c1 - c0)]])
    nom = "banda_alta_%s.png" % BACKDROP[K]
    Image.fromarray(lienzo, "RGBA").save(os.path.join(SALIDA, nom))
    Image.fromarray(lienzo, "RGBA").save(os.path.join(TEMP, "%s_tira.png" % BACKDROP[K]))
    print("banda empaquetada: %s  512x%d anclada a mundo x=%d (datos en [%d..%d])" %
          (nom, ALTO, BANDA_X0_MUNDO, wmin, wmax))


if __name__ == "__main__":
    main()
