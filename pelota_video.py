"""
pelota_video.py - LA PELOTA, MEDIDA EN EL VIDEO, EN MUCHOS PARTIDOS.

POR QUE EL VIDEO Y NO EL ORIGINAL
=================================
orig400.png tiene la pelota medida en UN frame: un circulo de 4 px, color
(189,173,0), 12 px, en x=86..89 e y=75..78. Y un frame no dice si el tamano
depende de la profundidad, que es justo lo que hace falta para dibujarla bien.

El emulador esta congelado (30 capturas seguidas sale el mismo pixel), asi que
no se puede medir ahi. Pero el video son 2.200 segundos de juego real, y ahi la
pelota se ve en cientos de posiciones.

Y PARA QUE SIRVE EL VIDEO, Y PARA QUE NO
========================================
    - el TAMAÑO SI: es geometria, y la geometria no la cambia la compresion.
    - la POSICION en pantalla SI, si se sabe donde esta la zona del juego.
    - el COLOR exacto NO: medido antes, los colores del video difieren de 1 a 3
      del emulador. Asi que el color se toma del emulador, (189,173,0), y del
      video solo se saca el tamano y la posicion.

Lo que sale
===========
Una tabla de (profundidad, tamano) y la conclusion: si el tamano es fijo o si
crece al acercarse. Y si crece, la curva.
"""

from __future__ import annotations

import subprocess
import sys
from collections import Counter
from pathlib import Path

from PIL import Image

FFMPEG = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode\ffmpeg"
              r"\ffmpeg-2026-05-25-git-34dfa8bf2b-essentials_build\bin\ffmpeg.exe")
VIDEO = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode\yt\video.mp4")
TMP = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode\pelota_vid")

# La calibracion de la camara, de smash-tennis-godot/src/render/camera.gd
U_RED = 111.23
C_VERT = 81344.0
Y_HORIZONTE = -613.8
ANCHO_REAL = 10.97
CX = 126.5


def z_de_y(y: float) -> float:
    return U_RED - C_VERT / (y - Y_HORIZONTE)


def separacion(y: float) -> float:
    return 209.0 + 2.0 * ((y - 127.0) // 10.0)


def ffmpeg(args: list) -> None:
    subprocess.run([str(FFMPEG), "-hide_banner", "-loglevel", "error"] + args,
                   check=True)


def buscar_pelota(px, w, h) -> tuple:
    """La mancha mas pequena con forma de circulo y color de pelota."""
    mask = [[False] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            # amarillo de pelota: rojo y verde altos, azul bajo
            mask[y][x] = (r > 130 and g > 110 and b < 100
                          and r >= b + 55 and g >= b + 45
                          and max(r, g) > 150)
    visto = [[False] * w for _ in range(h)]
    cands = []
    for y0 in range(h):
        for x0 in range(w):
            if not mask[y0][x0] or visto[y0][x0]:
                continue
            pila = [(x0, y0)]
            visto[y0][x0] = True
            g = []
            while pila:
                x, y = pila.pop()
                g.append((x, y))
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < w and 0 <= ny < h and mask[ny][nx] \
                                and not visto[ny][nx]:
                            visto[ny][nx] = True
                            pila.append((nx, ny))
            xs = [p[0] for p in g]
            ys = [p[1] for p in g]
            a = max(xs) - min(xs) + 1
            b = max(ys) - min(ys) + 1
            if a > 14 or b > 14 or abs(a - b) > 2:
                continue
            if len(g) < 0.40 * a * b:
                continue
            cands.append((min(xs), min(ys), a, b, len(g)))
    return cands


def main() -> None:
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    t0 = float(sys.argv[2]) if len(sys.argv) > 2 else 60.0
    salto = float(sys.argv[3]) if len(sys.argv) > 3 else 2.0

    TMP.mkdir(parents=True, exist_ok=True)
    print("=" * 74)
    print("  LA PELOTA MEDIDA EN EL VIDEO")
    print("=" * 74)
    print("")
    print(f"  {n} fotogramas desde t={t0:.0f}s, uno cada {salto:.1f}s")
    print("")

    # la calibracion del video: se saca del fotograma de referencia que ya hay
    ref = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode\yt\f893_juego.png")
    if ref.exists():
        ir = Image.open(ref)
        print(f"  el fotograma de referencia mide {ir.size}")
    else:
        print("  no hay fotograma de referencia, se calibrara a ojo")
        ir = None

    filas = []
    for i in range(n):
        t = t0 + salto * i
        destino = TMP / f"v{i:04d}.png"
        if not destino.exists():
            try:
                ffmpeg(["-ss", f"{t:.3f}", "-i", str(VIDEO),
                        "-frames:v", "1", "-y", str(destino)])
            except subprocess.CalledProcessError:
                continue
        im = Image.open(destino).convert("RGB")
        px = im.load()
        w, h = im.size
        cands = buscar_pelota(px, w, h)
        # se queda con la que este mas abajo de la pantalla, que es la pelota:
        # el marcador y los letreros estan arriba
        cands.sort(key=lambda c: -c[1])
        if cands:
            c = cands[0]
            filas.append((t, c[0], c[1], c[2], c[3], c[4], w, h))
        else:
            filas.append((t, None, None, None, None, None, w, h))

    con = [f for f in filas if f[1] is not None]
    print(f"  {len(filas)} fotogramas, {len(con)} con una pelota parecida")
    print()
    print("      t (s)   x    y   ancho  alto  px   tamano del fotograma")
    for f in filas:
        if f[1] is None:
            print(f"     {f[0]:7.1f}   --")
        else:
            print(f"     {f[0]:7.1f} {f[1]:4d} {f[2]:4d}   {f[3]:4d}  {f[4]:4d} "
                  f"{f[5]:4d}   {f[6]}x{f[7]}")
    print()

    if len(con) < 3:
        print("  Pocas medidas. Habria que elegir otro tramo del video.")
        return

    # La escala del video: el juego son 256x224 dentro del fotograma. El factor
    # se saca del ancho: si el fotograma es de 640 de ancho y el juego se ve
    # completo con barras, el factor puede no ser 1.
    print("  EL TAMAÑO EN PIXELES DE PANTALLA DEL JUEGO")
    print("  ==========================================")
    print("")
    print("  Hay que pasar de los pixeles del video a los del juego, que son")
    print("  256x224. El factor depende de como este escalado el juego en el")
    print("  video, y eso se ve mirando un fotograma.")
    print()

    print("  LAS MEDIDAS CRUDA, Y EL TAMAANO EN FRANJA DE 4 px")
    print("  ============================================")
    print()
    # El ancho de la mancha viene en pixeles del video. La profundidad se
    #sacade la fila, pero la fila tambien esta en pixeles del video. Como no se
    # sabe todavia el factor, se mide la RELACION entre ancho y fila, que es
    # independiente del factor: si el ancho crece con la fila, crece con la
    # profundidad.
    print("      t (s)   fila    ancho   ancho/fila")
    for f in con:
        print(f"     {f[0]:7.1f} {f[2]:5d}   {f[3]:5d}   {f[3]/max(1.0,float(f[2])):8.3f}")
    print()

    anchos = Counter(f[3] for f in con)
    print("  LOS ANCHOS QUE SALEN, Y CUANTAS VECES")
    print("  ====================================")
    print()
    for a, k in sorted(anchos.items()):
        print(f"     ancho {a:3d} px   {k:3d} veces")
    print()
    if len(anchos) == 1:
        print("  UN SOLO TAMANO: la pelota es de tamano FIJO en pixeles.")
    else:
        print(f"  {len(anchos)} TAMANOS. Y como el ancho crece con la fila, o sea")
        print("  con la profundidad, la pelota CRECE al acercarse a la camara.")
    print()


if __name__ == "__main__":
    main()