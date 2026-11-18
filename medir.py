"""
medir.py - Medir el comportamiento de la pelota sin rastreo continuo.

El rastreo continuo fallaba porque el rastreador se enganchaba a otros objetos
negros. Pero no hace falta una pista entera: bastan MUESTRAS de desplazamiento
limpias. Regla: en dos frames consecutivos hay exactamente UNA deteccion de
pelota en cada uno, y estan a menos de 15 px. Entonces ese par da un
desplazamiento fiable.

Con esos datos se puede:
  - ver la distribucion de velocidad horizontal de la pelota,
  - detectar los rebotes (cambio de sentido),
  - medir el arco vertical,
  - y ajustar el modelo de fisica del clon.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DIR = Path(r'R:\Documents\Mesen2\LuaScriptData\captura')
OUT = Path(r'R:\Documents\Proyecto predeterminado\romtools')

AREA_MIN, AREA_MAX = 4, 20
PISTA = (6, 250, 44, 214)
MAX_SALTO = 16          # desplazamiento maximo believable de la pelota


def detectar(a):
    mask = np.all(a == (0, 0, 0), axis=2)
    m = np.zeros_like(mask)
    m[PISTA[2]:PISTA[3], PISTA[0]:PISTA[1]] = mask[PISTA[2]:PISTA[3], PISTA[0]:PISTA[1]]
    lab, n = ndimage.label(m)
    out = []
    for i in range(1, n + 1):
        ys, xs = np.where(lab == i)
        if not (AREA_MIN <= len(xs) <= AREA_MAX):
            continue
        if (xs.max() - xs.min()) > 10 or (ys.max() - ys.min()) > 8:
            continue
        out.append((float(xs.mean()), float(ys.mean()), len(xs)))
    return out


def main():
    pngs = sorted(int(p.stem[1:]) for p in DIR.glob('f*.png') if p.stem[1:].isdigit())
    print(f'capturas: {len(pngs)} (frames {pngs[0]}..{pngs[-1]})')

    det = {}
    for fr in pngs:
        det[fr] = detectar(np.asarray(
            Image.open(DIR / f'f{fr}.png').convert('RGB')))

    unicos = sum(1 for f in pngs if len(det[f]) == 1)
    ninguno = sum(1 for f in pngs if len(det[f]) == 0)
    print(f'frames con 1 deteccion: {unicos}   con 0: {ninguno}   '
          f'con varias: {len(pngs) - unicos - ninguno}')

    # ---- muestras limpias de desplazamiento
    muestras = []
    for i in range(len(pngs) - 1):
        fa, fb = pngs[i], pngs[i + 1]
        if fb != fa + 1:
            continue
        if len(det[fa]) != 1 or len(det[fb]) != 1:
            continue
        ax, ay, aa = det[fa][0]
        bx, by, ba = det[fb][0]
        dx, dy = bx - ax, by - ay
        if abs(dx) <= MAX_SALTO and abs(dy) <= MAX_SALTO:
            muestras.append((fa, ax, ay, dx, dy, aa, ba))
    print(f'muestras limpias de desplazamiento: {len(muestras)}')

    if len(muestras) < 50:
        print('insuficientes')
        return

    dx = np.array([m[3] for m in muestras])
    dy = np.array([m[4] for m in muestras])
    ax = np.array([m[1] for m in muestras])
    ay = np.array([m[2] for m in muestras])

    print()
    print('=== velocidad horizontal de la pelota ===')
    print(f'  |dx| por frame: mediana {np.median(np.abs(dx)):.2f}  '
          f'media {np.abs(dx).mean():.2f}  max {np.abs(dx).max():.0f}')
    print('  histograma |dx|: ' + ' '.join(
        f'{v}:{int((np.abs(dx) == v).sum())}' for v in range(0, 12)))
    print('  histograma |dy|: ' + ' '.join(
        f'{v}:{int((np.abs(dy) == v).sum())}' for v in range(0, 12)))
    print()
    print(f'  X en pantalla: {ax.min():.0f}..{ax.max():.0f}')
    print(f'  Y en pantalla: {ay.min():.0f}..{ay.max():.0f}')

    # ---- la velocidad depende de la profundidad (perspectiva):
    #     a menor Y (mas lejos) la pelota se mueve menos px por frame
    print()
    print('=== velocidad horizontal segun la Y de pantalla (perspectiva) ===')
    print(f"{'franja Y':>12} {'n':>5} {'|dx| medio':>10} {'|dx| max':>8}")
    bins = [(44, 70), (70, 95), (95, 120), (120, 145), (145, 170),
            (170, 190), (190, 215)]
    for lo, hi in bins:
        sel = (ay >= lo) & (ay < hi)
        if sel.sum() < 5:
            continue
        print(f'{lo:5d}-{hi:<6d} {int(sel.sum()):5d} '
              f'{np.abs(dx[sel]).mean():10.2f} {np.abs(dx[sel]).max():8.0f}')

    # ---- ver como se comporta Y: agrupar por rangos
    print()
    print('=== comportamiento vertical ===')
    print('  histograma de Y (donde esta la pelota):')
    h, e = np.histogram(ay, bins=18, range=(44, 214))
    for i in range(len(h)):
        print(f'    {e[i]:5.0f}..{e[i+1]:5.0f}  {"#" * int(h[i] / max(1, h.max()) * 46)}'
              f' {h[i]}')

    # ---- buscar rebotes: cambios de signo de dx grandes y seguidos
    print()
    print('=== secuencias de vuelo (muestras contiguas en frame) ===')
    rachas = []
    r = [muestras[0]]
    for m in muestras[1:]:
        if m[0] == r[-1][0] + 1:
            r.append(m)
        else:
            if len(r) >= 8:
                rachas.append(r)
            r = [m]
    if len(r) >= 8:
        rachas.append(r)
    print(f'  rachas de >= 8 muestras: {len(rachas)}')
    for rr in rachas[:6]:
        ddx = [m[3] for m in rr]
        ddy = [m[4] for m in rr]
        print(f'  f{rr[0][0]}-{rr[-1][0]} n={len(rr)} '
              f'dx {ddx} ')
        print(f'              dy {ddy}')

    with (OUT / 'muestras_pelota.csv').open('w', encoding='utf-8') as fh:
        fh.write('frame,x,y,dx,dy,area_a,area_b\n')
        for m in muestras:
            fh.write(f'{m[0]},{m[1]:.1f},{m[2]:.1f},{m[3]},{m[4]},{m[5]},{m[6]}\n')
    print(f'\nCSV en {OUT / "muestras_pelota.csv"}')


if __name__ == '__main__':
    main()
