#!/usr/bin/env python3
"""EL VUELO DEL INTRO, medido frame a frame en el video (forma/comportamiento).

El usuario (2026-10-25): "el paneo del principio ocurre desde el centro hacia
la derecha y luego abajo.  necesito que empiece arriba".  La tabla que estaba
sonando en el arranque NO era el intro: era el DIP entre puntos de m7probe
(panos.csv).  El intro real esta en el video (f820..f965) y en las capturas
ROM del estadio (spc_band_alta); las dos fuentes coinciden en que EMPIEZA
ARRIBA (la estructura/valla arriba y la cancha abajo) y desciende al encuadre
de juego.

Que mide este script: para cada frame del video, el paneo (dx, dy) en
coordenadas del clon (256x224, pan = desplazamiento del contenido), usando
las lineas blancas de la cancha como referencia.

    * dy = fila_detectada - fila_esperada(linea)   (4 lineas: fondo lejano
      y=47, servicio lejano y=78, servicio cerca y=163, fondo cercano y=205.5,
      las mismas cinco que calibraron camera.gd en m7probe/t00400.png);
    * dx = centro_detectado - 128  (el centro de la cancha es x=128 y el
      paneo horizontal es un desplazamiento puro del contenido).

El desambiguo es TEMPORAL: se arranca en un frame de juego (dy~0, todas las
lineas visibles) y se retrocede frame a frame buscando dy solo en una ventana
de +/-14 px alrededor del valor anterior.  Con la continuidad no hay ambiguedad
aunque solo se vea una linea.

Ademas imprime dif = media de |f(n)-f(n-1)| durante el vuelo: sirve para ver
la cadencia interna del juego (si el juego va a 50 fps y el video a 30, un
cada tres frames sale con dif~0).

Uso:
    python mide_intro_video.py
Salida:
    salida/intro_video.csv  (frame, dif, dy, dx, n)
    imprime el resumen del vuelo
"""
from __future__ import annotations

import csv
import os

import cv2
import numpy as np

BASE = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(BASE, "salida")
VID = r"C:\Users\gab3\AppData\Local\Temp\opencode\smash_video.mp4"

# area de juego dentro del frame 640x360 (4:3 con PAR 7:6): 448x336
VX0, VY0, VX1, VY1 = 96, 12, 544, 348
AN, AL = VX1 - VX0, VY1 - VY0          # 448 x 336
SX, SY = 256.0 / AN, 224.0 / AL        # crop -> ref

# las cuatro lineas horizontales blancas (ref, camera.gd 9-20)
LINEAS = (47.0, 78.0, 163.0, 205.5)


def separacion(y: float) -> float:
    """Anchura de la cancha en fila y (la regla escalonada medida, camera.gd 26-40)."""
    return 209.0 + 2.0 * np.floor((y - 127.0) / 10.0)


def segmentos(img: np.ndarray) -> list[tuple[float, float, float]]:
    """Lineas blancas horizontales -> [(fila_ref, ancho_ref, centro_ref)]."""
    w = (img.min(axis=2) > 150).astype(np.uint8)
    filas = np.nonzero(w.sum(axis=1) > 55)[0]
    out: list[tuple[float, float, float]] = []
    i = 0
    while i < len(filas):
        j = i
        while j + 1 < len(filas) and filas[j + 1] <= filas[j] + 2:
            j += 1
        bloque = w[filas[i]:filas[j] + 1].max(axis=0)
        # la linea mas larga del bloque (evita juntar dos cosas blancas)
        mejor, a0, a1 = 0, -1, -1
        k = 0
        while k < len(bloque):
            if bloque[k]:
                k0 = k
                while k < len(bloque) and bloque[k]:
                    k += 1
                if k - k0 > mejor:
                    mejor, a0, a1 = k - k0, k0, k
            else:
                k += 1
        if mejor >= 55:
            fc = (int(filas[i]) + int(filas[j])) / 2.0
            out.append((fc * SY, mejor * SX, (a0 + a1) / 2.0 * SX))
        i = j + 1
    return out


def encaja(dy: float, segs: list[tuple[float, float, float]]):
    """Devuelve (n, dx_medio, parejas) del mejor dx para este dy."""
    parejas = []
    for (fr, an, ce) in segs:
        mejor = None
        for L in LINEAS:
            if abs(fr - (L + dy)) <= 3.5 and abs(an - separacion(L + dy)) <= 24:
                if mejor is None or abs(fr - (L + dy)) < mejor[0]:
                    mejor = (abs(fr - (L + dy)), L)
        if mejor is not None:
            parejas.append((ce - 128.0))
    if not parejas:
        return 0, None, []
    return len(parejas), float(np.mean(parejas)), parejas


def main() -> None:
    cap = cv2.VideoCapture(VID)
    ok, fr = cap.read()
    n = 0
    while ok and n < 780:
        ok, fr = cap.read()
        n += 1
    if not ok:
        raise SystemExit("no pude llegar al frame 780")

    prev_dy: float | None = None
    prev_dx: float | None = None
    prev_rgb: np.ndarray | None = None
    ini, fin = 780, 968          # fin: antes de que aparezca la tarjeta (f970)
    frames = [(n, fr)]
    while ok and n < fin:
        ok, fr = cap.read()
        if not ok:
            break
        n += 1
        frames.append((n, fr))
    cap.release()

    # de atras (juego) hacia delante (inicio del intro)
    res: dict[int, tuple] = {}
    for (nn, fr) in reversed(frames):
        j = fr[VY0:VY1, VX0:VX1]
        rgb = cv2.cvtColor(j, cv2.COLOR_BGR2RGB)
        dif = 0.0 if prev_rgb is None else float(np.abs(rgb.astype(np.int16) - prev_rgb).mean())
        prev_rgb = rgb
        segs = segmentos(j)
        if not segs:
            res[nn] = (None, None, 0, dif)
            continue
        if prev_dy is None:
            candidatos = np.arange(-30.0, 30.01, 0.5)
        else:
            candidatos = np.arange(prev_dy - 14.0, prev_dy + 14.01, 0.5)
        mejor = None
        for dy in candidatos:
            n_, dx, _ = encaja(float(dy), segs)
            if n_ == 0:
                continue
            clave = (n_, -abs(dy - (prev_dy if prev_dy is not None else 0.0)),
                     -(abs(dx - prev_dx) if prev_dx is not None else 0.0))
            if mejor is None or clave > mejor[0]:
                mejor = (clave, float(dy), dx)
        if mejor is None:
            res[nn] = (None, None, 0, dif)
        else:
            _, dy, dx = mejor
            res[nn] = (dy, dx, int(mejor[0][0]), dif)
            prev_dy, prev_dx = dy, dx

    os.makedirs(SALIDA, exist_ok=True)
    path = os.path.join(SALIDA, "intro_video.csv")
    with open(path, "w", newline="", encoding="utf-8") as h:
        w = csv.writer(h)
        w.writerow(["frame", "dif", "dy", "dx", "n"])
        for nn in sorted(res):
            dy, dx, k, dif = res[nn]
            w.writerow([nn, round(dif, 2), "" if dy is None else round(dy, 1),
                        "" if dx is None else round(dx, 1), k])
    print("escrito", path)
    print("\nframe   dif    dy     dx    n")
    for nn in sorted(res):
        dy, dx, k, dif = res[nn]
        if 810 <= nn <= 980:
            print("%5d %5.1f %6s %6s %3d" % (nn, dif,
                  "-" if dy is None else "%.1f" % dy,
                  "-" if dx is None else "%.1f" % dx, k))


if __name__ == "__main__":
    main()
