"""
pelota_video3.py - LA PELOTA EN EL VIDEO, YA SIN EL MARCADOR DE PUNTOS.

QUE SE HA VISTO EN LOS INTENTOS ANTERIORES
=========================================
1. El primer detector ("lo mas amarillo y mas abajo") se comia raquetas de
   jugadores.

2. El segundo, con el filtro del anillo, devolvia solo manchas de 1x1 de tonos
   de piel y de cesped quemado por el video. El filtro era correcto pero no
   exigia que la mancha tuviera tamano: 1x1 pasa cualquier filtro.

3. Mirando los fotogramas A MANO se vio el motivo de fondo: entre puntos hay un
   MARCADOR ENORME, un rectangulo de dos filas con MATT 0 y MARINA 0, los
   cronometros y el letrero de namco, que tapa casi toda la cancha. Y en esos
   fotogramas no hay pelota porque no hay juego.

ASI QUE AHORA
=============
    - Se salta los fotogramas con marcador, que se detectan por el color del
      fondo del marcador, que es un ROJO OSCURO y un AZUL OSCURO que no salen
      en la cancha.
    - Se exige que la mancha tenga 3 px o mas de ancho.
    - Se exige que la pelota sea de UN SOLO COLOR: el circulo del original es de
      un color plano, y eso es lo que la distingue de un borde con
      sombreado.

Y LO QUE SE BUSCA AL FINAL
=========================
La tabla de (profundidad, tamano). Con ella se decide si la pelota es de tamano
fijo, como un sprite, o si escala.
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
TMP = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode\pelota_v3")

U_RED = 111.23
C_VERT = 81344.0
Y_HORIZONTE = -613.8
REF_W, REF_H = 256, 224

# El color de la pelota, medido en orig400.png.
BALL = (189, 173, 0)


def z_de_y(y: float) -> float:
    return U_RED - C_VERT / (y - Y_HORIZONTE)


def cerca(c, ref, tol=34) -> bool:
    return (abs(c[0] - ref[0]) <= tol and abs(c[1] - ref[1]) <= tol
            and abs(c[2] - ref[2]) <= tol + 30)


def hay_marcador(px, w, h) -> bool:
    """El marcador es un rectangulo enorme de rojo o azul muy oscuro."""
    n = 0
    for y in range(60, h - 60, 4):
        for x in range(20, w - 20, 4):
            r, g, b = px[x, y]
            if (r > 70 and g < 45 and b < 45) or (b > 60 and r < 45 and g < 45):
                n += 1
    return n > 400


def buscar(px, w, h) -> list:
    mask = [[False] * w for _ in range(h)]
    for y in range(2, h - 2):
        for x in range(2, w - 2):
            if cerca(px[x, y], BALL):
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
            if a < 3 or b < 3 or a > 20 or b > 20:
                continue
            if len(g) < 0.40 * a * b:
                continue
            cnt = Counter(px[p[0], p[1]] for p in g)
            dom, nd = cnt.most_common(1)[0]
            # la pelota es de UN SOLO color
            if nd < 0.6 * len(g):
                continue
            out.append((min(xs), min(ys), a, b, len(g), dom))
    return out


def main() -> None:
    t0 = float(sys.argv[1]) if len(sys.argv) > 1 else 880.0
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 60
    salto = float(sys.argv[3]) if len(sys.argv) > 3 else 0.34

    TMP.mkdir(parents=True, exist_ok=True)
    print("=" * 74)
    print("  LA PELOTA EN EL VIDEO, SIN EL MARCADOR DE PUNTOS")
    print("=" * 74)
    print("")
    print(f"  {n} fotogramas desde t={t0:.1f}s, uno cada {salto:.2f}s")
    print(f"  color buscado: {BALL}, que es el medido en orig400.png")
    print()

    # la zona del juego: se saca de los pixeles que no son ni negro ni marcador
    zona = None
    filas = []
    n_marcador = 0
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
        px = im.load()
        w, h = im.size
        if hay_marcador(px, w, h):
            n_marcador += 1
            filas.append((t, None))
            continue
        filas.append((t, buscar(px, w, h)))

    con = [(t, c) for t, c in filas if c]
    print(f"  {len(filas)} fotogramas: {n_marcador} con marcador (descartados), "
          f"{len(con)} con algo parecido a la pelota")
    print()

    if not con:
        print("  NADA todavia. Se puede probar otro tramo, o bajar la tolerancia")
        print("  del color.")
        print()
        print("  Lo que sale por fotograma, para ver que hay:")
        for t, c in filas[:20]:
            print(f"     t={t:7.2f}  {'marcador' if c is None else str(len(c))}")
        return

    print("      t (s)   x    y   ancho  alto  px   color dominante")
    for t, cs in con:
        for c in cs:
            print(f"     {t:7.2f} {c[0]:4d} {c[1]:4d}   {c[2]:4d}  {c[3]:4d} "
                  f"{c[4]:4d}   {c[5]}")

    anchos = Counter(c[2] for _, cs in con for c in cs)
    print()
    print("  LOS ANCHOS EN PIXELES DE VIDEO")
    for a, k in sorted(anchos.items()):
        print(f"     ancho {a:3d}   {k:3d} veces")
    print()
    print("  Y EN PIXELES DEL JUEGO, con el factor de escala")
    print("  -----------------------------------------------")
    print("  El juego son 256x224 y en el video el ancho de la cancha es de unos")
    print("  437 px de video, o sea un factor de 1,71 en x. Como el ancho de la")
    print("  pelota va en X, ese es el factor que hay que usar.")
    print()
    for a, k in sorted(anchos.items()):
        print(f"     {a:3d} px de video  ->  {a/1.707:5.2f} px del juego   "
              f"({k} veces)")
    print()
    print("  Y el de orig400.png, que es el dato del emulador:")
    print("     4 px del juego, con la pelota a z = -6,7 m")
    print()


if __name__ == "__main__":
    main()