"""
colorpelota.py - De que color es realmente la pelota en el original.

El rastreador anterior buscaba negro puro y se quedaba pegado a las raquetas
y a las sombras: 94% de los frames tienen mas de una deteccion y las pistas
salen con velocidad 0. En la captura f3500.png la pelota se ve AMARILLA.

Aqui se inventarian los colores poco frecuentes y se busca el que forma blobs
pequenos, moviles y dentro de la pista.
"""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).parent))
from camara_orig import Y_FAR, Y_NEAR, Y0, X0_IZQ, X0_DER, PENDIENTE

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DIR = Path(r'K:\Documents\Mesen2\LuaScriptData\captura')


def dentro(x, y):
    if not (Y_FAR - 3 <= y <= Y_NEAR + 3):
        return False
    return (X0_IZQ + PENDIENTE * (y - Y0) - 3 <= x <=
            X0_DER + PENDIENTE * (y - Y0) + 3)


def main():
    frames = sorted(int(p.stem[1:]) for p in DIR.glob('f*.png')
                    if p.stem[1:].isdigit())
    sel = frames[::9][:200]
    print(f'muestras: {len(sel)} frames cada 9')

    # ---- inventario de colores en 12 frames
    cont = Counter()
    for fr in sel[:12]:
        img = np.asarray(Image.open(DIR / f'f{fr}.png').convert('RGB'))
        for c, n in zip(*np.unique(img.reshape(-1, 3), axis=0,
                                   return_counts=True)):
            cont[tuple(int(v) for v in c)] += int(n)
    print()
    print('=== colores, con frecuencia y saturacion ===')
    print('   color            n(total)   sat   R    G    B')
    for c, n in cont.most_common(30):
        r, g, b = c
        print(f'  {str(c):18s} {n:7d}  {max(c) - min(c):4d}  '
              f'{r:3d} {g:3d} {b:3d}')

    # ---- para cada color raro, buscar blobs pequenos y moviles
    print()
    print('=== que colores forman blobs PEQUENOS (area 2..25) dentro de la pista ===')
    for c, _n in cont.most_common(24):
        cond = np.all(np.asarray(c, dtype=np.int16), axis=-1) if False else None
        posee = []
        for fr in sel[:30]:
            img = np.asarray(Image.open(DIR / f'f{fr}.png').convert('RGB'))
            m = np.all(img == np.asarray(c, dtype=np.uint8), axis=2)
            lab, nl = ndimage.label(m)
            if nl == 0:
                continue
            for i, sl in enumerate(ndimage.find_objects(lab), start=1):
                ys, xs = sl
                w, h = xs.stop - xs.start, ys.stop - ys.start
                area = int((lab[sl] == i).sum())
                if not (2 <= area <= 25):
                    continue
                if w > 8 or h > 8:
                    continue
                yy, xx = np.nonzero(lab[sl] == i)
                cx, cy = xx.mean() + xs.start, yy.mean() + ys.start
                if dentro(cx, cy):
                    posee.append((fr, cx, cy, area))
        if len(posee) >= 8:
            frs = [p[0] for p in posee]
            areas = [p[3] for p in posee]
            print(f'  {str(c):18s} {len(posee):4d} blobs en 30 frames  '
                  f'frames distintos {len(set(frs)):3d}  '
                  f'area {min(areas)}..{max(areas)}')
            for p in posee[:6]:
                print(f'        f{p[0]}  ({p[1]:6.1f}, {p[2]:6.1f})  '
                      f'n={p[3]}')


if __name__ == '__main__':
    main()