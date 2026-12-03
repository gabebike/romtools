import os
import time
from PIL import Image
import numpy as np
import pygame
import sys

sys.path.insert(0, r"R:\Documents\Proyecto predeterminado\smash-tennis-py\src")
from sim.characters import PALETAS_ROM, C

base_dir = r"R:\Documents\Proyecto predeterminado\smash-tennis-py"
anim_png = os.path.join(base_dir, "assets", "anim", "anim_atlas.png")

im = Image.open(anim_png).convert("RGBA")
arr_base = np.array(im)

t0 = time.time()
cached_surfaces = {}

def build_recolor(arr, ch):
    pal = PALETAS_ROM.get(ch.idx, PALETAS_ROM[0])
    s = pal["shirt"]
    h = pal["hair"]
    k = pal["skin"]
    sh = pal.get("shorts", [(255, 255, 255), (214, 214, 214), (165, 165, 165), (115, 115, 115)])

    out = arr.copy()
    r = out[:, :, 0]
    g = out[:, :, 1]
    b = out[:, :, 2]
    a = out[:, :, 3]

    color_map = [
        ((198, 0, 0), s[0]),
        ((165, 0, 0), s[1]),
        ((132, 0, 0), s[2]),
        ((206, 41, 16), s[0]),
        ((165, 41, 16), s[1]),
        ((66, 123, 189), h[0]),
        ((24, 90, 140), h[1]),
        ((24, 57, 115), h[2]),
        ((16, 16, 66), h[2]),
        ((189, 173, 0), h[0]),
        ((165, 132, 107), h[1]),
        ((107, 66, 0), h[2]),
        ((239, 173, 99), k[0]),
        ((206, 140, 66), k[1]),
        ((181, 115, 41), k[2]),
        ((148, 90, 24), k[3]),
        ((41, 41, 99), sh[1]),
        ((181, 90, 255), sh[0]),
        ((140, 57, 206), sh[1]),
        ((90, 24, 148), sh[2]),
        ((49, 0, 99), sh[3]),
    ]
    if sh[0] != (255, 255, 255):
        color_map.extend([
            ((255, 255, 255), sh[0]),
            ((214, 214, 214), sh[1]),
            ((165, 165, 165), sh[2]),
            ((115, 115, 115), sh[3]),
        ])

    for (src_r, src_g, src_b), (dst_r, dst_g, dst_b) in color_map:
        mask = (a > 0) & (r == src_r) & (g == src_g) & (b == src_b)
        r[mask] = dst_r
        g[mask] = dst_g
        b[mask] = dst_b

    return out

for ch in C:
    out_arr = build_recolor(arr_base, ch)
    # create pygame surface
    # pygame.image.frombuffer(out_arr.tobytes(), (1024, 897), 'RGBA')
    pass

t1 = time.time()
print(f"Recolored 20 characters in {t1 - t0:.3f} s ({(t1 - t0)/20*1000:.1f} ms/char)")
