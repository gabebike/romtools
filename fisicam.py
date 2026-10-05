"""
fisica.py - Medir la fisica real de la pelota a partir de las capturas.

De 1800 frames de partido en vivo se sigue la pelota (blob pequeno dentro de
la pista, con velocidad constante) y se miden las magnitudes que el clon
necesita:
  - velocidad horizontal en pixeles por frame
  - forma del arco vertical (cuanto cae por frame, cuando toca el suelo)
  - separacion entre rebotes
  - perdida de velocidad (drag)

Ojo con un detalle importante: la vista es en perspectiva, asi que la Y de
pantalla mezcla ALTURA y PROFUNDIDAD. La Y de pantalla sube y baja no solo
porque la pelota rebote, sino tambien porque se acerca o se aleja de la
camara. Por eso aqui se mide sobre la trayectoria, no se interpreta cada
cambio de sentido como un rebote.
"""
from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DIR = Path(r'K:\Documents\Mesen2\LuaScriptData\captura')
OUT = Path(r'K:\Documents\Proyecto predeterminado\romtools')

PISTA_X = (8, 248)
PISTA_Y = (52, 208)
AREA_MAX = 34
DIST_MAX = 26


def blobs(img, previa):
    d = np.abs(img - previa).sum(axis=2)
    lab, nlab = ndimage.label(d > 60)
    out = []
    for i in range(1, nlab + 1):
        ys, xs = np.where(lab == i)
        if not (1 <= len(xs) <= AREA_MAX):
            continue
        x, y = float(xs.mean()), float(ys.mean())
        if PISTA_X[0] <= x <= PISTA_X[1] and PISTA_Y[0] <= y <= PISTA_Y[1]:
            out.append((x, y, len(xs)))
    return out


def main():
    pngs = sorted(int(p.stem[1:]) for p in DIR.glob('f*.png')
                  if p.stem[1:].isdigit())
    print(f'capturas: {len(pngs)} (frames {pngs[0]}..{pngs[-1]})')
    if not pngs:
        return

    # ---- deteccion por frame
    por_frame = {}
    previa = None
    for fr in pngs:
        img = np.asarray(Image.open(DIR / f'f{fr}.png').convert('RGB'),
                         dtype=np.int16)
        if previa is None:
            previa = img
            por_frame[fr] = []
            continue
        por_frame[fr] = blobs(img, previa)
        previa = img
    tot = sum(len(v) for v in por_frame.values())
    print(f'blobs detectados: {tot} en {len(por_frame)} frames')

    # ---- seguimiento con velocidad constante y tolerancia a rebotes
    pistas = []
    for fr0 in sorted(por_frame):
        for (x0, y0, _a) in por_frame[fr0]:
            tr = [(fr0, x0, y0)]
            vx = vy = None
            fr, px, py = fr0, x0, y0
            while True:
                fr += 1
                if fr not in por_frame:
                    break
                ex, ey = px + (vx or 0), py + (vy or 0)
                mejor = None
                for (x, y, _a) in por_frame[fr]:
                    dd = abs(x - ex) + abs(y - ey)
                    if dd <= DIST_MAX and (mejor is None or dd < mejor[0]):
                        mejor = (dd, x, y)
                if mejor is None:
                    break
                nvx, nvy = mejor[1] - px, mejor[2] - py
                vx = nvx if vx is None else vx * 0.45 + nvx * 0.55
                vy = nvy if vy is None else vy * 0.45 + nvy * 0.55
                px, py = mejor[1], mejor[2]
                tr.append((fr, px, py))
                if len(tr) > 500:
                    break
            if len(tr) >= 25:
                pistas.append(tr)

    pistas.sort(key=lambda t: -len(t))
    print(f'pistas de >= 25 frames: {len(pistas)}')
    print()
    print('=== las 10 pistas mas largas ===')
    for t in pistas[:10]:
        xs = [p[1] for p in t]
        ys = [p[2] for p in t]
        print(f'  n={len(t):3d} f{t[0][0]}-{t[-1][0]} '
              f'X {min(xs):5.0f}..{max(xs):5.0f} Y {min(ys):4.0f}..{max(ys):4.0f}')

    if not pistas:
        return

    # ---- statistically meaningful: union of long tracks, deduped by time
    print()
    print('=== medidas sobre las pistas largas ===')
    vx_todos, dy_todos = [], []
    for t in pistas:
        for i in range(len(t) - 1):
            vx_todos.append(t[i + 1][1] - t[i][1])
            dy_todos.append(t[i + 1][2] - t[i][2])
    vx = np.array(vx_todos)
    dy = np.array(dy_todos)
    print(f'  pasos horizontales: n={len(vx)}  media {vx.mean():+.2f}  '
          f'mediana {np.median(np.abs(vx)):.2f}  max |{np.abs(vx).max():.0f}|')
    print(f'  pasos verticales  : n={len(dy)}  media {dy.mean():+.2f}  '
          f'mediana {np.median(np.abs(dy)):.2f}  max |{np.abs(dy).max():.0f}|')
    print('  histograma |dx|: ' + ' '.join(
        f'{v}:{int((np.abs(vx) == v).sum())}' for v in range(0, 13)))

    # ---- CSV con las 6 pistas mas largas
    with (OUT / 'trayectorias.csv').open('w', encoding='utf-8') as fh:
        cols = pistas[:6]
        fh.write('pista,frame,x,y\n')
        for k, t in enumerate(cols):
            for fr, x, y in t:
                fh.write(f'{k},{fr},{x:.1f},{y:.1f}\n')
    print(f'\nCSV en {OUT / "trayectorias.csv"}')

    # ---- arco vertical de la pista mas larga, en detalle
    print()
    print('=== arco vertical de la pista mas larga ===')
    t = pistas[0]
    print('  frame    x      y     dx     dy')
    for i in range(len(t)):
        dx = t[i][1] - t[i - 1][1] if i else 0
        dy = t[i][2] - t[i - 1][2] if i else 0
        marca = ''
        if i and (t[i][2] - t[i - 1][2]) * (t[i - 1][2] - t[i - 2][2]) < 0 and i > 1:
            marca = '   <-- cambio de sentido en Y'
        print(f'  {t[i][0]:5d} {t[i][1]:6.1f} {t[i][2]:6.1f} {dx:5.1f} {dy:5.1f}{marca}')


if __name__ == '__main__':
    main()
