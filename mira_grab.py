# -*- coding: utf-8 -*-
"""Analiza la secuencia grabada del CLON (--grabar): pan de camara + marcador.

Entrada:  g_0000.png..  (g_i = frame de render 150+i), 896x672 -> 256x224
          NEAREST (calibracion: x*3.5, y*3).

Mide por frame (offset ABSOLUTO de pan, misma ley que medir_panos.py:
screen = mundo + pan, con t00400 del ROM = (0,0) y la misma pista):

  * pan_y: fila de la LINEA DE FONDO LEJANO (color de linea nocturno
    (148,148,165)/(140,148,255), run largo >=80 en x40..216) - 47.
  * pan_x: correlacion de la banda de la RED (filas 104..110 + pan_y)
    contra la misma banda de t00400 (rompe, unicamente cuando la red
    esta en pantalla: la llamada amarilla empieza en y111 y no ensucia).
  * marcador: px blancos (231,231,231) en la caja del HUD (y0..31,
    x0..101); el palette nocturno no tiene blancos puros, asi que sirve
    de detector del estado PUNTO.

USO:  python mira_grab.py [prefijo] [frame0]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

M7 = Path(r"R:\Documents\Mesen2\LuaScriptData\m7probe")
LINEAS = [(148, 148, 165), (140, 148, 255), (165, 165, 165)]
BLANCO = (231, 231, 231)
REF = None


def mascara_lineas(a):
    m = np.zeros(a.shape[:2], bool)
    for c in LINEAS:
        m |= ((a[:, :, 0] == c[0]) & (a[:, :, 1] == c[1])
              & (a[:, :, 2] == c[2]))
    return m


def maxrun(v):
    best = cur = 0
    for x in v:
        cur = cur + 1 if x else 0
        if cur > best:
            best = cur
    return best


def banda_red(a):
    """Fila T del bloque de la RED (>=8 filas seguidas con suma de linea).

    La red es lo UNICO con 8+ filas seguidas sumando >=80 px de colores de
    linea por fila (la linea de fondo es 1-2 filas, la de servicio 1, la
    banda lavanda de abajo no es color de linea y el resto de filas de la
    pista suman <80, ver line_scan sobre t00400).  Se usa SUMA y no run
    contiguo porque el tramado de la red es un patron cortado.

    Ir por el bloque (y no por la fila mas alta con run largo) evita el
    choque con la caja del marcador: con pan_y=-31 la linea de fondo cae
    en la fila 16, dentro de la caja, y el antiguo detector top-down
    confundia la linea de servicio (fila 47) con el fondo y devolvia
    pan_y=0 (pan_x salia -130 de correlacion sobre una banda que no era
    la de la red).  El bloque de la red vive en filas 72..119 para
    pan_y en [-31, +2]: nunca lo pisa ni el HUD del marcador (0..31) ni
    las llamadas (130..152), que no se mueven con el pan.
    """
    m = mascara_lineas(a)
    filas = m[:, 4:252].sum(axis=1) >= 80
    for y in range(0, 217):
        if filas[y:y + 8].all():
            return y
    return None


def pan_y(a):
    """Offset vertical de pan: el bloque de la red empieza en la 103."""
    t = banda_red(a)
    return None if t is None else t - 103


def pan_x(a, py):
    if py is None:
        return None
    y0 = 104 + py
    if y0 < 0 or y0 + 7 > 224:
        return None
    banda = a[y0:y0 + 7].astype(np.int16)
    mejor = None
    for s in range(-130, 81):
        xs = np.arange(max(0, s), min(256, 256 + s))
        if len(xs) < 60:
            continue
        d = np.median(np.abs(banda[:, xs] - REF[:, xs - s]), axis=0).sum()
        if mejor is None or d < mejor[1]:
            mejor = (s, d)
    return mejor[0] if mejor else None


def marcador(a):
    b = ((a[:, :, 0] == BLANCO[0]) & (a[:, :, 1] == BLANCO[1])
         & (a[:, :, 2] == BLANCO[2]))
    return int(b[0:32, 0:102].sum()) >= 30


def main():
    global REF
    ref_a = np.asarray(Image.open(M7 / "t00400.png").convert("RGB"))
    REF = ref_a[104:111].astype(np.int16)

    pref = sys.argv[1] if len(sys.argv) > 1 else \
        r"C:\Users\gab3\AppData\Local\Temp\opencode\g_"
    f0 = int(sys.argv[2]) if len(sys.argv) > 2 else 150
    archivos = sorted(Path(pref).parent.glob(Path(pref).name + "*.png"))
    print("frames: %d" % len(archivos))

    filas = []
    for i, p in enumerate(archivos):
        im = Image.open(p).convert("RGB").resize((256, 224), Image.NEAREST)
        a = np.asarray(im)
        py = pan_y(a)
        px = pan_x(a, py)
        filas.append((f0 + i, px, py, marcador(a)))

    xs = [r[1] for r in filas if r[1] is not None]
    ys = [r[2] for r in filas if r[2] is not None]
    print("pan_x medido en %d frames: rango [%s, %s]"
          % (len(xs), min(xs) if xs else "-", max(xs) if xs else "-"))
    print("pan_y medido en %d frames: rango [%s, %s]"
          % (len(ys), min(ys) if ys else "-", max(ys) if ys else "-"))

    print("\nmuestra cada 15 f (f, panx, pany, MARC):")
    for f, px, py, mc in filas[::15]:
        print("  f%4d  pan=(%s,%s)%s" % (f, px, py, "  MARCADOR" if mc else ""))

    # cambios de pan tras el arranque (primer frame con pan medido)
    print("\ncambios de pan (primeros 80 tras arrancar):")
    n = 0
    ant = (None, None)
    for f, px, py, _mc in filas:
        if (px, py) != ant and px is not None and py is not None:
            if n < 80:
                print("  f%4d  pan=(%3d,%3d)" % (f, px, py))
                n += 1
            ant = (px, py)

    # direccion de los desplazamientos post-arranque
    movs = []
    ant = None
    for f, px, py, _mc in filas:
        if px is None or py is None:
            ant = None
            continue
        if ant is not None and (px, py) != ant:
            movs.append((f, px - ant[0], py - ant[1]))
        ant = (px, py)
    if movs:
        der = sum(1 for _f, dx, dy in movs if dx > 0)
        izq = sum(1 for _f, dx, dy in movs if dx < 0)
        aba = sum(1 for _f, dx, dy in movs if dy > 0)
        arr = sum(1 for _f, dx, dy in movs if dy < 0)
        print("\ncambios de pan: %d (dx>0 %d, dx<0 %d, dy>0 %d, dy<0 %d)"
              % (len(movs), der, izq, aba, arr))
        print("  |dx| max cambio: %d   |dy| max cambio: %d"
              % (max(abs(dx) for _f, dx, _d in movs),
                 max(abs(dy) for _f, _d, dy in movs)))

    # ventanas de marcador
    vents = []
    for f, _px, _py, mc in filas:
        if mc:
            if vents and f - vents[-1][1] <= 4:
                vents[-1][1] = f
            else:
                vents.append([f, f])
    print("\nventanas de marcador: %s" % vents)


if __name__ == "__main__":
    main()
