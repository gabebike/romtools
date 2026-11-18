# -*- coding: utf-8 -*-
"""Compara figura_izq.png con las columnas de juez_izq_demo.png (dx +17/+20).

USO:  python compara_figizq.py [dx]

Si el juez extraido de buf_6128 es el mismo objeto que figura_izq (filo en
mundo 0..6), con dx=+17 sus columnas mundo 0..6 = mi sprite[4:11] (bbox en
pantalla x13); con dx=+20 = mi sprite[7:11] truncado.  A dy +2 mi fila 0 =
mundo 94 = fila 0 de figura_izq (anclada en 94).
"""
import sys

import numpy as np
from PIL import Image

DX = int(sys.argv[1]) if len(sys.argv) > 1 else 17
A = (r"R:\Documents\Proyecto predeterminado\romtools"
     r"\salida\juez_izq_demo_crop.png")
B = (r"R:\Documents\Proyecto predeterminado\smash-tennis-godot"
     r"\assets\sprites\figura_izq.png")

a = np.asarray(Image.open(A).convert("RGBA")).astype(int)
b = np.asarray(Image.open(B).convert("RGBA")).astype(int)
print("juez_izq_demo", a.shape, " figura_izq", b.shape, " dx=%+d" % DX)

# mi bbox empieza en pantalla x13, y96 (dy+2 -> mundo94 = fila0 de figura)
c0 = DX - 13                # columna de mi sprite que toca el mundo 0
print("figura_izq cols0..6 = mi sprite cols %d..%d" % (c0, c0 + 6))

n_iguales = n_tot = 0
print("\nfila  juez_izq_demo[c0:c0+7]       figura_izq")


def f(px):
    if px[3] < 0:
        return " ?? "
    return ("%02x%02x%02x" % px[:3]) if px[3] else "----"


for y in range(min(a.shape[0], b.shape[0])):
    # solape: mi[c0..c0+7) contra figura[0..7), recortado a lo disponible
    lo, hi = max(c0, 0), min(c0 + 7, a.shape[1])
    fa = [tuple(px) for px in a[y, lo:hi]]
    fb = [tuple(px) for px in b[y, lo - c0:hi - c0]]
    fa += [(-1, -1, -1, -1)] * (7 - len(fa))   # fuera del sprite
    fb += [(-1, -1, -1, -1)] * (7 - len(fb))
    n_tot += sum(1 for p, q in zip(fa, fb) if p[3] >= 0 and q[3] >= 0)
    n_iguales += sum(1 for p, q in zip(fa, fb)
                     if p[3] >= 0 and q[3] >= 0 and p == q)
    if fa != fb:
        print("%3d   %-26s %s" % (y, " ".join(f(p) for p in fa),
                                  " ".join(f(q) for q in fb)))
print("\ncoinciden %d/%d px = %.1f%%" % (n_iguales, n_tot,
                                         100.0 * n_iguales / n_tot))
