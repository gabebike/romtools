#!/usr/bin/env python3
"""EL VUELO DEL INTRO, medido por bandas de color (robusto) en el video.

El usuario (2026-10-25): "el paneo del principio ocurre desde el centro hacia
la derecha y luego abajo.  necesito que empiece arriba".  La tabla que sonaba
en el arranque era el DIP entre puntos (panos.csv), no el intro; el intro real
esta en el video (f815..f965).

Version 2 (la 1 hacia tracking de lineas blancas y se enganchaba a la raya de
la valla publicitaria, en mundo ~-15: dy salia ~60 px bajo el real).  Aqui:

  * dy por FRONTERAS de COLOR, ancladas a mundos conocidos (mismo truco que
    el cotejo del muro):
        valla/estructura -> mundo <= 0      suelo tan  -> 1..46
        pista verde      -> 47..205         red        -> 103..118
        marron delimitado -> 206..302 (96 filas exactas del muro)
    dy = fila_detectada - mundo.  Tres rasgos por frame (fondo lejano, red,
    fondo cercano); se acepta el frame solo si los presentes coinciden
    dentro de 14 px (o si hay un solo rasgo, se toma y se marca n=1).
    La valla es TEAL (G~B): clase A, y nunca vale como pista.  El fondo
    lejano exige que encima no haya una banda marron de mas de 16 filas
    (eso seria el borde del cesped, no la linea).

  * dx por la EXTENSION HORIZONTAL DEL VERDE en las filas de pista (los
    jugadores tapan la linea blanca, pero no ensanchan el verde): centro =
    (min+max)/2 del verde por fila, mediana sobre la banda -> dx = centro-128.
    Se rechazan filas que llegan al borde del encuadre.

Validacion previa a mano: f825=+126, f855=+53, f870=-72, f900=-158, f960=+2
(el de f900 ademas cuadra porque la banda marron mide 96 filas exactas).

Salida: salida/intro_video2.csv (frame, dy, dx, rasgos)
"""
from __future__ import annotations

import csv
import os

import cv2
import numpy as np

BASE = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(BASE, "salida")
VID = r"C:\Users\gab3\AppData\Local\Temp\opencode\smash_video.mp4"
VX0, VY0, VX1, VY1 = 96, 12, 544, 348
SX, SY = 256.0 / (VX1 - VX0), 224.0 / (VY1 - VY0)

LINEAS = (47.0, 78.0, 163.0, 205.5)
MUNDO_RED = 103.0


def clasificar(img: np.ndarray) -> list[str]:
    """Clase cada 4 filas ref: C pista, G cesped, B marron, T tan, A valla,
    W claro, . mixto."""
    clases = []
    for r0 in range(0, 224, 4):
        y0, y1 = int(r0 / SY), max(int(r0 / SY) + 1, int((r0 + 4) / SY))
        R, G, B = img[y0:y1].reshape(-1, 3).mean(axis=0)
        if R > G + 30 and R > B + 50:
            c = "B"                              # marron (suelo/muro)
        elif B > R + 10 and G > R + 10:
            c = "A"                              # valla teal (B y G por encima de R)
        elif G > R + 40:
            c = "G"                              # cesped saturado / pista oscura / red
        elif G > R and G > B:
            c = "C"                              # verde de pista
        elif abs(R - G) < 12 and abs(G - B) < 12 and R > 150:
            c = "W"
        elif R > 140 and G > 120 and B < 130:
            c = "T"                              # tan / estructura
        else:
            c = "."
        clases.append(c)
    return clases


def dy_por_bandas(cl: list[str]) -> list[float]:
    n = len(cl)
    rasgos: list[float] = []

    # fondo cercano: pista/linea -> marron (el muro, mundo 206).  Encima
    # puede haber la propia linea blanca (clase W o .), no solo verde.
    for i in range(3, n - 2):
        if cl[i] == "B" and cl[i - 1] in ("C", "G", "W", ".") and \
           all(x == "B" for x in cl[i:i + 3]):
            rasgos.append(i * 4.0 - 206.0)
            break

    # banda teal del borde del muro (mundo 302..305) sobre marron largo:
    # valida los frames hundidos donde el fondo lejano ya no se ve
    for i in range(8, n - 1):
        if cl[i] == "A" and cl[i - 1] == "B" and \
           sum(1 for x in cl[i - 8:i] if x == "B") >= 5:
            j = i
            while j < n and cl[j] == "A":
                j += 1
            if (j - i) * 4 >= 4:
                rasgos.append(i * 4.0 - 302.0)
                break

    # fondo lejano: transicion no-pista -> pista con pista larga detras.
    #  * si encima hay una banda marron de mas de 16 filas -> es el borde del
    #    cesped (mundo 303+), no la linea de fondo;
    #  * subiendo por bloques hay que tocar T/B (el suelo tan) sin pasar antes
    #    por verde: asi la linea de servicio (punto y seguido sobre pista) no
    #    se cuela como fondo.
    for i in range(1, n - 5):
        if cl[i] in ("C", "G") and cl[i - 1] in ("T", "B", "W", ".") and \
           sum(1 for x in cl[i:i + 12] if x in ("C", "G")) >= 9:
            k, marron = i - 1, 0
            while k >= 0 and cl[k] == "B":
                marron += 1
                k -= 1
            if marron > 16:
                continue
            k, visto = i - 1, False
            while k >= 0 and k >= i - 8:
                if cl[k] in ("T", "B"):
                    visto = True
                    break
                if cl[k] in ("C", "G"):
                    break
                k -= 1
            if visto:
                rasgos.append(i * 4.0 - 47.0)
                break

    # (sin rasgo de "red": la pista oscura del cesped tambien es G y hacia
    # falsos positivos; fondo lejano + fondo cercano cubren todo el rango de dy)
    return rasgos


def dx_por_verde(img: np.ndarray, dy: float) -> float | None:
    """Centro del verde en las filas de pista -> dx (robusto a la linea tapada)."""
    y0 = int(max(0.0, 47.0 + dy + 6.0) / SY)
    y1 = int(min(223.0, 205.0 + dy - 6.0) / SY)
    if y1 - y0 < 8:
        return None
    centros = []
    for y in range(y0, y1, 2):
        R = img[y, :, 0].astype(int)
        G = img[y, :, 1].astype(int)
        B = img[y, :, 2].astype(int)
        verde = (G > R + 10) & (G > B + 20) & (R > 60) & ~(np.abs(G - B) < 20)
        idx = np.nonzero(verde)[0]
        if len(idx) < 60 or idx.min() == 0 or idx.max() >= img.shape[1] - 1:
            continue
        ancho_ref = (idx.max() - idx.min()) * SX
        if not (140.0 <= ancho_ref <= 235.0):           # la cancha mide 209..223
            continue
        centros.append((idx.min() + idx.max()) / 2.0)
    if len(centros) < 3:
        return None
    return float(np.median(centros)) * SX - 128.0


def main() -> None:
    cap = cv2.VideoCapture(VID)
    ok, fr = cap.read()
    n = 0
    while ok and n < 812:
        ok, fr = cap.read()
        n += 1
    filas = []
    prev_g: np.ndarray | None = None
    ax = ay = 0.0                      # correlacion de fase acumulada (ref px)
    fase: dict[int, tuple[float, float]] = {}
    while ok and n <= 968:
        j = fr[VY0:VY1, VX0:VX1]
        rgb = cv2.cvtColor(j, cv2.COLOR_BGR2RGB).astype(int)
        rasgos = dy_por_bandas(clasificar(rgb))
        dy = None
        if rasgos:
            if max(rasgos) - min(rasgos) <= 14:
                dy = float(np.median(rasgos))
            elif len(rasgos) == 1:
                dy = rasgos[0]
        dx = None
        if dy is not None:
            dx = dx_por_verde(rgb, dy)

        # correlacion de fase entre frames consecutivos (a 1/4 de resolucion)
        g = cv2.resize(cv2.cvtColor(j, cv2.COLOR_RGB2GRAY),
                       (112, 84), interpolation=cv2.INTER_AREA).astype(np.float32)
        if prev_g is not None:
            s, _ = cv2.phaseCorrelate(prev_g, g)
            ax += s[0] * 4 * SX
            ay += s[1] * 4 * SY
        prev_g = g
        fase[n] = (ax, ay)

        filas.append((n, dy, dx, rasgos))
        n += 1
        ok, fr = cap.read()
    cap.release()

    # anclar la fase en f960 (encuadre de juego, dy~+2, dx~+1)
    if 960 in fase and 968 in fase:
        ox = 1.0 - fase[960][0]
        oy = 2.0 - fase[960][1]
    else:
        ox = oy = 0.0

    os.makedirs(SALIDA, exist_ok=True)
    p = os.path.join(SALIDA, "intro_video2.csv")
    with open(p, "w", newline="", encoding="utf-8") as h:
        w = csv.writer(h)
        w.writerow(["frame", "dy", "dx", "dy_fase", "dx_fase", "rasgos"])
        for (nn, dy, dx, rg) in filas:
            fx, fy = fase.get(nn, (float("nan"), float("nan")))
            w.writerow([nn, "" if dy is None else round(dy, 1),
                        "" if dx is None else round(dx, 1),
                        round(fy + oy, 1), round(fx + ox, 1),
                        " ".join("%.0f" % r for r in rg)])
    print("escrito", p)
    print("frame   dy    dyF    dx   dxF   rasgos")
    for (nn, dy, dx, rg) in filas:
        fx, fy = fase.get(nn, (float("nan"), float("nan")))
        if nn % 5 == 0 or nn in (815, 825, 855, 870, 900, 960):
            print("%5d %5s %5s %5s %5s   %s" % (nn,
                  "-" if dy is None else "%+.0f" % dy, "%+.0f" % (fy + oy),
                  "-" if dx is None else "%+.0f" % dx, "%+.0f" % (fx + ox),
                  " ".join("%+.0f" % r for r in rg)))


if __name__ == "__main__":
    main()
