"""
pelota_video2.py - LA PELOTA EN EL VIDEO, CON UN DETECTOR QUE NO CONFUNDA A LOS
JUGADORES.

POR QUE OTRO DETECTOR
=====================
El primero ("lo mas amarillo y mas abajo de la pantalla") se comia partes de los
jugadores: en t=893,5salio una mancha de 10x12 en (292,314), que es la raqueta
del jugador de abajo. Mirando el fotograma a mano se ve que ese frame no tiene
pelota visible.

LA REGLA QUE SI FUNCIONA
========================
La pelota es un circulo SOLIDO de UN SOLO COLOR, y lo que le rodea es CESPPED.
Un jugador es un conjunto de muitos colores, as que un pixel de la pelota tiene
en las 8 direcciones vecinos que son de la pista.

Eso es una condicion muy fuerte: un pixel de la pelota tiene los 8 vecinos de
pista, y un pixel del centro de un jugador no (tiene al lado mas jugador).

ASI QUE:
    1. Se busca el pixel cuyo color sea de pelota (amarillo, azul bajo).
    2. Se comprueba que los 8 vecinos son de pista.
    3. Se agrupan los que pasan el filtro.
    4. Un grupo que cabe en un circulo de 3 a 14 px es la pelota.

Y ADEMAS: LA ZONA DEL JUEGO EN EL VIDEO
======================================
El video es de 640x360 y el juego son 256x224. Se mide la zona del juego
buscando el rectangulo no negro, para saber el factor de escala y poder
convertir la fila de pantalla en profundidad con la calibracion de camera.gd.
"""

from __future__ import annotations

import subprocess
import sys
from collections import Counter, deque
from pathlib import Path

from PIL import Image

FFMPEG = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode\ffmpeg"
              r"\ffmpeg-2026-05-25-git-34dfa8bf2b-essentials_build\bin\ffmpeg.exe")
VIDEO = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode\yt\video.mp4")
TMP = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode\pelota_v2")

U_RED = 111.23
C_VERT = 81344.0
Y_HORIZONTE = -613.8
ANCHO_REAL = 10.97
REF_W, REF_H = 256, 224


def z_de_y(y: float) -> float:
    return U_RED - C_VERT / (y - Y_HORIZONTE)


def es_amarillo(c) -> bool:
    r, g, b = c
    return (r > 120 and g > 100 and b < 110 and r >= b + 45 and g >= b + 35
            and abs(r - g) < 70)


def zona_juego(im: Image.Image) -> tuple:
    """El rectangulo no negro, que es donde esta el juego."""
    px = im.load()
    w, h = im.size
    xs, ys = [], []
    for y in range(0, h, 2):
        for x in range(0, w, 2):
            r, g, b = px[x, y]
            if r + g + b > 60:
                xs.append(x)
                ys.append(y)
    if not xs:
        return 0, 0, w, h
    return min(xs), min(ys), max(xs), max(ys)


def buscar(px, w, h) -> list:
    mask = [[False] * w for _ in range(h)]
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            if not es_amarillo(px[x, y]):
                continue
            # los 8 vecinos tienen que ser "no amarillos", o sea pista o jugador
            # de otro color. Y para que sea la pelota y no un detalle del
            # jugador, los 8 tienen que ser de la PISTA.
            anillo_ok = True
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    if es_amarillo(px[x + dx, y + dy]):
                        anillo_ok = False
                        break
                if not anillo_ok:
                    break
            if anillo_ok:
                mask[y][x] = True
    visto = [[False] * w for _ in range(h)]
    out = []
    for y0 in range(h):
        for x0 in range(w):
            if not mask[y0][x0] or visto[y0][x0]:
                continue
            dq = deque([(x0, y0)])
            visto[y0][x0] = True
            g = []
            while dq:
                x, y = dq.popleft()
                g.append((x, y))
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < w and 0 <= ny < h and mask[ny][nx] \
                                and not visto[ny][nx]:
                            visto[ny][nx] = True
                            dq.append((nx, ny))
            xs = [p[0] for p in g]
            ys = [p[1] for p in g]
            a = max(xs) - min(xs) + 1
            b = max(ys) - min(ys) + 1
            if a > 16 or b > 16:
                continue
            if len(g) < 0.35 * a * b:
                continue
            cnt = Counter(px[p[0], p[1]] for p in g)
            out.append((min(xs), min(ys), a, b, len(g),
                        cnt.most_common(1)[0][0]))
    return out


def main() -> None:
    t0 = float(sys.argv[1]) if len(sys.argv) > 1 else 880.0
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 40
    salto = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5

    TMP.mkdir(parents=True, exist_ok=True)
    print("=" * 74)
    print("  LA PELOTA EN EL VIDEO, CON EL DETECTOR DEL ANILLO")
    print("=" * 74)
    print("")
    print(f"  {n} fotogramas desde t={t0:.1f}s, uno cada {salto:.2f}s")
    print("")

    filas = []
    zona = None
    for i in range(n):
        t = t0 + salto * i
        d = TMP / f"f{i:04d}.png"
        if not d.exists():
            try:
                subprocess.run([str(FFMPEG), "-hide_banner", "-loglevel", "error",
                                "-ss", f"{t:.3f}", "-i", str(VIDEO),
                                "-frames:v", "1", "-y", str(d)], check=True)
            except subprocess.CalledProcessError:
                continue
        im = Image.open(d).convert("RGB")
        if zona is None:
            zona = zona_juego(im)
            print(f"  la zona del juego en el video es {zona}  "
                  f"(de {im.size[0]}x{im.size[1]})")
            zz = (zona[2] - zona[0] + 1, zona[3] - zona[1] + 1)
            print(f"  o sea {zz[0]}x{zz[1]} pixeles de video para {REF_W}x{REF_H} "
                  f"del juego")
            print(f"  factor de escala: {zz[0]/REF_W:.3f} en x y {zz[1]/REF_H:.3f} en y")
            print()
        px = im.load()
        cands = buscar(px, im.size[0], im.size[1])
        filas.append((t, cands))

    con = [(t, c) for t, c in filas if c]
    print(f"  {len(filas)} fotogramas, {len(con)} con algo que parece la pelota")
    print()
    if not con:
        print("  NADA. Puede que en ese tramo no haya pelota, o que el filtro")
        print("  del anillo sea demasiado estricto.")
        return

    print("      t (s)   x    y   ancho  alto  px  color")
    print()
    for t, cs in con:
        for c in cs:
            print(f"     {t:7.2f} {c[0]:4d} {c[1]:4d}   {c[2]:4d}  {c[3]:4d} "
                  f"{c[4]:4d}  {c[5]}")

    # convertir a pixeles del juego y a profundidad
    zx = (zona[2] - zona[0] + 1) / REF_W
    zy = (zona[3] - zona[1] + 1) / REF_H
    print()
    print("  EN PIXELES DEL JUEGO, Y LA PROFUNDIDAD")
    print("  ======================================")
    print()
    print("      t (s)   x_juego  y_juego   ancho_j   z (m)")
    print()
    medidas = []
    for t, cs in con:
        for c in cs:
            xj = (c[0] - zona[0]) / zx
            yj = (c[1] - zona[1]) / zy
            z = z_de_y(yj)
            aj = c[2] / zx
            medidas.append((z, aj))
            print(f"     {t:7.2f}   {xj:7.1f}  {yj:7.1f}   {aj:7.2f}  {z:6.2f}")
    print()
    if medidas:
        medidas.sort()
        print("  ORDENADAS POR PROFUNDIDAD, QUE ES LO QUE BUSCAMOS")
        print("  ==============================================")
        print()
        print("        z (m)    ancho de la pelota en px del juego")
        for z, a in medidas:
            print(f"     {z:8.2f}      {a:6.2f}")
        print()
        anchos = Counter(round(a, 1) for _, a in medidas)
        print("  LOS TAMANOS DISTINTOS:")
        for a, k in sorted(anchos.items()):
            print(f"     {a:6.2f} px   {k:3d} veces")
        print()
        if len(anchos) <= 2:
            print("  Uno o dos tamanos: la pelota es un SPRITE con tamano fijo,")
            print("  o con dos pasos. Que es lo normal en la SNES: los sprites no")
            print("  escalan con la profundidad, el juego cambia de sprite.")
        else:
            print("  Varios tamanos y crecen con la profundidad, o sea que la")
            print("  pelota escala. Habria que mirar si es continuo o a saltos.")


if __name__ == "__main__":
    main()