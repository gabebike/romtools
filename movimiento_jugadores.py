"""Movimiento de los cuatro jugadores, frame a frame, leido de la OAM.

Cada jugador se dibuja como un grupo de sprites 8x8 contiguos.  Se agrupan
las entradas de la OAM por proximidad y se toman los dos grupos con mas
sprites (los jugadores; el balon y su sombra son 2 sueltos).  De cada grupo:

    x    = media de las x (centro lateral)
    pie  = max(y) + 8 (la fila del suelo, que da la profundidad z)

Salida: tabla por frame + velocidades laterales (px/frame) y su histograma,
que es lo que necesita la IA del clon para saber a que velocidad se mueve el
jugador original.
"""
import struct
from pathlib import Path

import numpy as np

CARP = Path(r"R:\Documents\Mesen2\LuaScriptData\fisica2")
PASO_W = 4 + 131072
PASO_O = 4 + 544


def grupos_oam(oa):
    pts = []
    for e in range(128):
        x, y, t, a = (int(oa[e * 4]), int(oa[e * 4 + 1]),
                      int(oa[e * 4 + 2]), int(oa[e * 4 + 3]))
        if y >= 0xE0:
            continue
        pts.append((x, y, t, a, e))
    # union-find por cajas 8x8 expandidas 3 px
    n = len(pts)
    padre = list(range(n))

    def raiz(i):
        while padre[i] != i:
            padre[i] = padre[padre[i]]
            i = padre[i]
        return i

    for i in range(n):
        xi, yi = pts[i][0], pts[i][1]
        for j in range(i + 1, n):
            xj, yj = pts[j][0], pts[j][1]
            if abs(xi - xj) <= 11 and abs(yi - yj) <= 27:
                a, b = raiz(i), raiz(j)
                if a != b:
                    padre[a] = b
    comp = {}
    for i in range(n):
        comp.setdefault(raiz(i), []).append(pts[i])
    grupos = sorted(comp.values(), key=len, reverse=True)
    return grupos


def main():
    bw = (CARP / "wram.bin").read_bytes()
    bo = (CARP / "oam.bin").read_bytes()
    oam = {}
    for i in range(len(bo) // PASO_O):
        off = i * PASO_O
        oam[struct.unpack_from("<I", bo, off)[0]] = np.frombuffer(
            bo, dtype=np.uint8, count=544, offset=off + 4)

    filas = []
    for i in range(len(bw) // PASO_W):
        off = i * PASO_W
        f = struct.unpack_from("<I", bw, off)[0]
        if f not in oam:
            continue
        gs = grupos_oam(oam[f])
        jug = [g for g in gs if len(g) >= 2][:4]
        if len(jug) < 2:
            continue
        # el jugador mas cercano = el de pie mas abajo
        centros = []
        for g in jug:
            x = float(np.mean([p[0] for p in g]))
            pie = float(max(p[1] for p in g) + 8)
            centros.append((x, pie, len(g)))
        dentro = sorted(centros, key=lambda c: -c[1])[:2]
        filas.append((f, dentro))

    print("frame   x_cerca  pie_cerca  n   x_lejos  pie_lejos  n")
    for f, d in filas[:12]:
        a, b = d[0], d[1]
        print(f"{f:5d} {a[0]:8.1f} {a[1]:10.1f} {a[2]:2d} {b[0]:9.1f} {b[1]:10.1f} {b[2]:2d}")

    print(f"\n{len(filas)} frames con jugadores; "
          f"{filas[0][0]}..{filas[-1][0]}")

    # velocidad lateral por frame del jugador cercano
    vx, saltos = [], []
    for (f0, d0), (f1, d1) in zip(filas, filas[1:]):
        if f1 != f0 + 1:
            continue
        dx = d1[0][0] - d0[0][0]
        vx.append(abs(dx))
        saltos.append(abs(d1[0][1] - d0[0][1]))
    vx = np.array(vx)
    print(f"\nvelocidad lateral |dx| del jugador cercano (px/frame):")
    print(f"  mediana {np.median(vx):.2f}  p90 {np.percentile(vx, 90):.2f}  "
          f"max {vx.max():.2f}  (n={len(vx)})")
    h, bordes = np.histogram(vx, bins=[0, 0.5, 1, 1.5, 2, 2.5, 3, 4, 6, 100])
    for a, b, c in zip(bordes, bordes[1:], h):
        print(f"  {a:4.1f}..{b:4.1f} px/f: {c:4d}")
    dz = np.array(saltos)
    print(f"\ndesplazamiento en profundidad |dy_pie| (px/frame): "
          f"mediana {np.median(dz):.2f}  p95 {np.percentile(dz, 95):.2f}  "
          f"max {dz.max():.2f}")


if __name__ == "__main__":
    main()
