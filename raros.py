"""
raros.py - Los pixeles de color raro dentro de la pista: ahi esta la pelota.

La paleta del juego tiene ~24 colores. La pelota es un color MAS RARO que eso.
Se listan los pixeles dentro de la pista cuyo color no pertenece a la paleta
frecuente, agrupados en blobs, en varios frames.

Ademas guarda un recorte ampliado de la zona de la pelota para verla.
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
OUT = Path(r'K:\Documents\Proyecto predeterminado\romtools')


def dentro(x, y):
    if not (Y_FAR - 3 <= y <= Y_NEAR + 3):
        return False
    return (X0_IZQ + PENDIENTE * (y - Y0) - 3 <= x <=
            X0_DER + PENDIENTE * (y - Y0) + 3)


def mascara_pista():
    m = np.zeros((224, 256), dtype=bool)
    ys, xs = np.mgrid[0:224, 0:256]
    li = X0_IZQ + PENDIENTE * (ys - Y0) - 2
    ld = X0_DER + PENDIENTE * (ys - Y0) + 2
    m |= (ys >= Y_FAR - 2) & (ys <= Y_NEAR + 2) & (xs >= li) & (xs <= ld)
    return m


def main():
    frames = sorted(int(p.stem[1:]) for p in DIR.glob('f*.png')
                    if p.stem[1:].isdigit())
    pista = mascara_pista()

    # paleta frecuente sobre toda la captura
    cont = Counter()
    for fr in frames[::37]:
        img = np.asarray(Image.open(DIR / f'f{fr}.png').convert('RGB'))
        for c, n in zip(*np.unique(img.reshape(-1, 3), axis=0,
                                   return_counts=True)):
            cont[tuple(int(v) for v in c)] += int(n)
    paleta = {c for c, n in cont.items() if n >= 2000}
    print(f'colores totales: {len(cont)}   paleta frecuente: {len(paleta)}')

    print()
    print('=== pixeles de color RARO dentro de la pista, por frame ===')
    colores_raros = Counter()
    for fr in frames[::13][:140]:
        img = np.asarray(Image.open(DIR / f'f{fr}.png').convert('RGB'))
        H, W = img.shape[:2]
        raro = np.zeros((H, W), dtype=bool)
        for c in cont:
            if c in paleta:
                continue
            if dentro(W / 2, H / 2) is None:
                pass
            m = np.all(img == np.asarray(c, dtype=np.uint8), axis=2)
            if m.any():
                raro |= m
                colores_raros[c] += 1
        raro &= pista
        lab, nl = ndimage.label(raro)
        if nl == 0:
            continue
        salida = []
        for i, sl in enumerate(ndimage.find_objects(lab), start=1):
            ys, xs = sl
            w, h = xs.stop - xs.start, ys.stop - ys.start
            area = int((lab[sl] == i).sum())
            if not (1 <= area <= 14) or w > 8 or h > 8:
                continue
            sub = img[sl][lab[sl] == i]
            cc = Counter(tuple(int(v) for v in q) for q in sub)
            salida.append((area, xs.start + (xs.stop - xs.start) / 2,
                           ys.start + (ys.stop - ys.start) / 2,
                           cc.most_common(1)[0][0]))
        if salida:
            salida.sort(key=lambda s: -s[0])
            txt = '  '.join(
                f'({cx:.0f},{cy:.0f})n{a}{c}' for a, cx, cy, c in salida[:6])
            print(f'  f{fr}: {txt}')

    print()
    print('=== colores raros que aparecen dentro de la pista ===')
    for c, n in colores_raros.most_common(25):
        print(f'  {str(c):18s} frames {n:4d}   cont global {cont[c]}')


if __name__ == '__main__':
    main()