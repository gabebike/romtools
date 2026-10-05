"""
pelota3.py - Detector preciso de la pelota y medida de su fisica.

La pelota es un blob PURO NEGRO (0,0,0) de unos 6-16 pixeles, aislado, con
bbox de 5x3. Los jugadores tambien son negros pero mas grandes (19-27 px) y
con el pelo fusionado. El arbitro tambien.

Con un detector limpio se puede seguir la pelota durante rallies enteros y
medir lo que el clon necesita.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DIR = Path(r'K:\Documents\Mesen2\LuaScriptData\captura')
OUT = Path(r'K:\Documents\Proyecto predeterminado\romtools')

NEGRO_EXACTO = (0, 0, 0)
AREA_MIN, AREA_MAX = 5, 17
PISTA = (6, 250, 46, 212)         # xmin, xmax, ymin, ymax


def detectar(img):
    a = np.asarray(img.convert('RGB'))
    mask = np.all(a == NEGRO_EXACTO, axis=2)
    # la mascara debe quedar dentro de la pista
    m = np.zeros_like(mask)
    m[PISTA[2]:PISTA[3], PISTA[0]:PISTA[1]] = mask[PISTA[2]:PISTA[3], PISTA[0]:PISTA[1]]
    lab, n = ndimage.label(m)
    out = []
    for i in range(1, n + 1):
        ys, xs = np.where(lab == i)
        if not (AREA_MIN <= len(xs) <= AREA_MAX):
            continue
        if (xs.max() - xs.min()) > 9 or (ys.max() - ys.min()) > 7:
            continue
        out.append((float(xs.mean()), float(ys.mean()), len(xs)))
    return out


def main():
    pngs = sorted(int(p.stem[1:]) for p in DIR.glob('f*.png') if p.stem[1:].isdigit())
    print(f'capturas: {len(pngs)} (frames {pngs[0]}..{pngs[-1]})')

    # ---- deteccion
    pos = {}
    nmulti = 0
    for fr in pngs:
        b = detectar(Image.open(DIR / f'f{fr}.png'))
        if len(b) == 1:
            pos[fr] = b[0]
        elif len(b) > 1:
            nmulti += 1
    print(f'frames con UNA sola deteccion: {len(pos)}  '
          f'(con varias: {nmulti})')

    if not pos:
        print('sin detecciones')
        return

    frames = sorted(pos)
    print(f'cobertura: {frames[0]}..{frames[-1]}  '
          f'({100*len(frames)/len(pngs):.0f}% de las capturas)')

    xs = np.array([pos[f][0] for f in frames])
    ys = np.array([pos[f][1] for f in frames])
    print(f'  X {xs.min():.0f}..{xs.max():.0f}   Y {ys.min():.0f}..{ys.max():.0f}')

    # ---- rachas consecutivas: cada racha es un tramo sin perder la pelota
    rachas = []
    racha = [frames[0]]
    for f in frames[1:]:
        if f == racha[-1] + 1:
            racha.append(f)
        else:
            if len(racha) >= 20:
                rachas.append(racha)
            racha = [f]
    if len(racha) >= 20:
        rachas.append(racha)
    rachas.sort(key=len, reverse=True)
    print(f'rachas de >= 20 frames: {len(rachas)}  '
          f'(la mas larga: {len(rachas[0]) if rachas else 0})')

    # ---- medidas
    print()
    print('=== medidas sobre las rachas ===')
    vx, vy = [], []
    for r in rachas:
        for i in range(len(r) - 1):
            vx.append(pos[r[i + 1]][0] - pos[r[i]][0])
            vy.append(pos[r[i + 1]][1] - pos[r[i]][1])
    vx = np.array(vx)
    vy = np.array(vy)
    if len(vx):
        print(f'  pasos horizontales: n={len(vx)} media {vx.mean():+.2f} '
              f'mediana |{np.median(np.abs(vx)):.1f}| max |{np.abs(vx).max():.0f}|')
        print(f'  pasos verticales  : n={len(vy)} media {vy.mean():+.2f} '
              f'mediana |{np.median(np.abs(vy)):.1f}| max |{np.abs(vy).max():.0f}|')
        print('  histograma |dx|: ' + ' '.join(
            f'{v}:{int((np.abs(vx) == v).sum())}' for v in range(0, 12)))
        print('  histograma |dy|: ' + ' '.join(
            f'{v}:{int((np.abs(vy) == v).sum())}' for v in range(0, 12)))

    # ---- CSV de todo
    with (OUT / 'pelota_real.csv').open('w', encoding='utf-8') as fh:
        fh.write('frame,x,y,area\n')
        for f in frames:
            x, y, a = pos[f]
            fh.write(f'{f},{x:.2f},{y:.2f},{a}\n')
    print(f'\nCSV en {OUT / "pelota_real.csv"}')

    # ---- detalle de la racha mas larga
    if rachas:
        r = rachas[0]
        print()
        print(f'=== racha mas larga: frames {r[0]}..{r[-1]} '
              f'({len(r)} frames) ===')
        print(' frame     x     y    dx    dy')
        for i, f in enumerate(r):
            x, y, _ = pos[f]
            dx = pos[r[i + 1]][0] - x if i + 1 < len(r) else 0
            dy = pos[r[i + 1]][1] - y if i + 1 < len(r) else 0
            print(f'{f:6d} {x:6.1f} {y:5.1f} {dx:5.1f} {dy:5.1f}')


if __name__ == '__main__':
    main()
