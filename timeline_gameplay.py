#!/usr/bin/env python3
# timeline_gameplay.py - EL RITMO DEL GAMEPLAY, medido en las dos fuentes.
#
# El usuario (2026-10-24): "saca los menues y compara gameplay desde el
# video.  necesito que lo hagas lo mas fiel al material original".  Este
# script mide el TIMELINE de juego (sin menues) en las DOS fuentes:
#
#   A) m7probe (ROM nativo 256x224, colores del emulador): frames
#      1000..2400 de la demo del estadio.  Da el ciclo del original:
#      punto -> dip de camara -> prepara saque -> toss -> rally -> punto.
#   B) smash_video.mp4 (30 fps, forma/comportamiento): segmento de
#      gameplay del cesped, SIN menues (el segmento elegido es puro
#      juego: f1200..f3455, antes del final de clip).
#
# Para cada frame:
#   * dif   = media de |f(n) - f(n-1)|  (bajo = quieto, alto = movimiento)
#   * pelota = blob amarillo pequeno (2..40 px) con continuidad temporal
#     (los raquetes/kit amarillos pasan el color, pero tienen >40 px o
#     rompen la continuidad; la pelota se mueve <= 25 px/paso).
#
# Salida: CSV por fuente + resumen de segmentos.
from __future__ import annotations

import csv
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

M7 = Path(r"K:\Documents\Mesen2\LuaScriptData\m7probe")
VID = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode\smash_video.mp4")
OUT = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode\gameplay")

# area de juego del video dentro de su frame 640x360 (4:3 con PAR 7:6)
VX0, VY0, VX1, VY1 = 96, 12, 544, 348


def pelota(f: np.ndarray, prev: tuple[int, int] | None,
           salto: float = 30.0) -> tuple[int, int] | None:
    # OJO: el array es RGB (PIL y cv2.cvtColor(...,RGB)) - r es el canal 0.
    r, g, b = f[:, :, 0].astype(np.int16), f[:, :, 1].astype(np.int16), f[:, :, 2].astype(np.int16)
    # la pelota del ROM es amarilla (189,173,0) en su cara iluminada; la
    # sombreada baja a oliva, asi que el umbral es comodo por abajo.
    mascara = ((r > 150) & (g > 130) & (b < 110)).astype(np.uint8)
    n, lab, st, cent = cv2.connectedComponentsWithStats(mascara, 8)
    mejor, dmejor = None, 1e9
    for i in range(1, n):
        a = st[i, cv2.CC_STAT_AREA]
        if a < 2 or a > 40:
            continue
        x, y = cent[i]
        if prev is None:
            d = (x - 128) ** 2 + (y - 112) ** 2      # sin previo: el centro
        else:
            d = (x - prev[0]) ** 2 + (y - prev[1]) ** 2
        if d < dmejor:
            dmejor, mejor = d, (int(x), int(y))
    if mejor is None:
        return None
    # 30 px/paso de tolerancia; si se pierde, se re-adquiere con 80 px
    # (el vuela recto: una vuelta entera sin verla no cambia de rumbo).
    if prev is not None and dmejor > salto ** 2:
        if dmejor > 80 ** 2:
            return None
        return mejor
    return mejor


def serie(fuente: str, frames_n: int) -> None:
    prev = None
    perdidas = 0
    filas = []
    dif_prev = None
    if fuente == "m7":
        n0, n1 = 1000, 2400
        for n in range(n0, n1 + 1):
            p = M7 / ("t%05d.png" % n)
            if not p.is_file():
                continue
            f = np.asarray(Image.open(p).convert("RGB"), dtype=np.int16)
            d = 0.0 if dif_prev is None else float(np.abs(f - dif_prev).mean())
            dif_prev = f
            b = pelota(f, prev)
            if b is not None:
                prev, perdidas = b, 0
            else:
                perdidas += 1
                if perdidas > 12:              # perdida larga: readquirir al centro
                    prev = None
            filas.append((n, round(d, 2), "" if b is None else b[0], "" if b is None else b[1]))
    else:
        cap = cv2.VideoCapture(str(VID))
        cap.set(cv2.CAP_PROP_POS_FRAMES, frames_n)
        dif_prev = None
        n = frames_n
        while n < 3460:                       # hasta el final del clip, no del video
            ok, fr = cap.read()
            if not ok:
                break
            j = fr[VY0:VY1, VX0:VX1]
            f = cv2.cvtColor(j, cv2.COLOR_BGR2RGB).astype(np.int16)
            d = 0.0 if dif_prev is None else float(np.abs(f - dif_prev).mean())
            dif_prev = f
            b = pelota(f, prev)
            if b is not None:
                prev, perdidas = b, 0
            else:
                perdidas += 1
                if perdidas > 8:               # readquirir al salir de un oclusion
                    prev = None
            filas.append((n, round(d, 2), "" if b is None else b[0], "" if b is None else b[1]))
            n += 1
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / ("%s_timeline.csv" % fuente), "w", newline="") as h:
        w = csv.writer(h)
        w.writerow(["frame", "dif", "ball_x", "ball_y"])
        w.writerows(filas)
    resumen(filas, fuente)


def resumen(filas: list, fuente: str) -> None:
    """Segmenta por la dif: dip (>12), rally (2..12), quieto (<2)."""
    print("\n== %s: %d frames ==" % (fuente, len(filas)))
    seg = []
    tipo = None
    ini = filas[0][0]
    for (n, d, x, y) in filas:
        t = "dip" if d > 12 else ("rally" if d >= 2 else "quieto")
        if t != tipo:
            if tipo is not None:
                seg.append((tipo, ini, n - 1))
            tipo, ini = t, n
    seg.append((tipo, ini, filas[-1][0]))
    for (t, a, b) in seg:
        if b - a >= 2:
            print("  %-6s %5d..%5d  (%d frames)" % (t, a, b, b - a + 1))


if __name__ == "__main__":
    serie("m7", 0)
    serie("video", 1200)
