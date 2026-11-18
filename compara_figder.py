# -*- coding: utf-8 -*-
"""Compara la columna-filo de arbitro_demo.png con figura_der.png.

USO:  python compara_figder.py

Si la silla extraida de buf_7264 (dx -23 medido por la banda de la red) es el
mismo objeto que figura_der (filo en mundo 251..255), sus 5 columnas
izquierdas deben coincidir con figura_der.png (mismo mundo, dy 0).
"""
import numpy as np
from PIL import Image

A = (r"R:\Documents\Proyecto predeterminado\romtools"
     r"\salida\arbitro_demo_crop.png")
B = (r"R:\Documents\Proyecto predeterminado\smash-tennis-godot"
     r"\assets\sprites\figura_der.png")

a = np.asarray(Image.open(A).convert("RGBA")).astype(int)
b = np.asarray(Image.open(B).convert("RGBA")).astype(int)
print("arbitro_demo", a.shape, " figura_der", b.shape)

h = min(a.shape[0], b.shape[0])
n_iguales = n_tot = 0
print("\nfila  arbitro_demo[0:5]              figura_der")


def f(px):
    return ("%02x%02x%02x" % px[:3]) if px[3] else "----"


for y in range(h):
    fa = [tuple(px) for px in a[y, 0:5]]
    fb = [tuple(px) for px in b[y, 0:5]]
    n_tot += 5
    n_iguales += sum(1 for p, q in zip(fa, fb) if p == q)
    if fa != fb:
        print("%3d   %-30s %s" % (y, " ".join(f(p) for p in fa),
                                  " ".join(f(q) for q in fb)))
print("\ncoinciden %d/%d px = %.1f%%" % (n_iguales, n_tot,
                                         100.0 * n_iguales / n_tot))
