"""
sondas.py - Sondear la imagen del original para encontrar las lineas de pista.

El umbral anterior fallaba porque el fondo tambien es claro. Aqui se imprime
la estructura real de filas concretas: los tramos de color constante, para
identificar linea de fondo, linea de servicio, red y laterales.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DIR = Path(r'K:\Documents\Mesen2\LuaScriptData\captura')


def tramos(img, y, minpx=2):
    """Tramos de color casi constante a lo largo de la fila y."""
    fila = img[y]
    out = []
    ini = 0
    for x in range(1, len(fila) + 1):
        if x == len(fila):
            fin, ref = x, fila[x - 1]
        else:
            a, b = fila[x - 1].astype(int), fila[x].astype(int)
            if abs(int(a.sum()) - int(b.sum())) > 90:
                fin, ref = x, fila[x - 1]
            else:
                continue
        if fin - ini >= minpx:
            out.append((ini, fin - 1, tuple(int(v) for v in ref)))
        ini = fin
    return out


def main():
    fr = int(sys.argv[1]) if len(sys.argv) > 1 else 3500
    img = np.asarray(Image.open(DIR / f'f{fr}.png').convert('RGB'))
    print(f'f{fr}.png  {img.shape[1]}x{img.shape[0]}')
    print()

    print('=== histogramas de color (colores mas frecuentes) ===')
    flat = img.reshape(-1, 3)
    cols, cnt = np.unique(flat, axis=0, return_counts=True)
    orden = np.argsort(-cnt)[:16]
    for i in orden:
        c = tuple(int(v) for v in cols[i])
        print(f'  {c}  n={cnt[i]:6d}  lum={sum(c)//3:3d}  '
              f'sat={max(c)-min(c):3d}')

    print()
    print('=== filas clave: tramos de color constante ===')
    for y in [40, 45, 48, 50, 52, 55, 58, 60, 62, 65, 70, 80, 90, 95, 98, 100,
              102, 104, 106, 108, 110, 120, 130, 140, 150, 160, 170, 180,
              190, 194, 196, 198, 200]:
        t = tramos(img, y)
        desc = '  '.join(f'{a}-{b}:{c}' for a, b, c in t)
        print(f'y={y:3d}  {desc}')

    print()
    print('=== columnas clave (x constante), tramos en y ===')
    for x in [0, 10, 18, 24, 30, 60, 100, 128, 150, 200, 226, 234, 240, 250]:
        col = img[:, x]
        out = []
        ini = 0
        for y in range(1, len(col) + 1):
            if y == len(col):
                fin, ref = y, col[y - 1]
            else:
                a, b = col[y - 1].astype(int), col[y].astype(int)
                if abs(int(a.sum()) - int(b.sum())) > 90:
                    fin, ref = y, col[y - 1]
                else:
                    continue
            if fin - ini >= 2:
                out.append((ini, fin - 1, tuple(int(v) for v in ref)))
            ini = fin
        desc = '  '.join(f'{a}-{b}:{c}' for a, b, c in out)
        print(f'x={x:3d}  {desc}')


if __name__ == '__main__':
    main()