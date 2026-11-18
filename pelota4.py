"""
pelota4.py - Rastreo robusto de la pelota y medidas de su fisica.

En el 58% de los frames hay VARIAS detecciones (rackets, lineas de pista,
sombra, pelo). En vez de descartar el frame, se elige la deteccion mas
consistente con la posicion predicha (velocidad constante del frame anterior),
que es como se rastrea un objeto en un video.

Salida: pelota_real.csv con (frame, x, y) y las medidas de la fisica.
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
SALTO_MAX = 26          # distancia maxima al punto predicho
PERDON = 3              # frames que se puede perder y seguir la pista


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
    print(f'capturas: {len(pngs)}')
    det = {}
    for fr in pngs:
        a = np.asarray(Image.open(DIR / f'f{fr}.png').convert('RGB'))
        det[fr] = detectar(a)

    # ---- rastreo: empieza en cada deteccion y sigue la mas probable
    print('rastreando...', flush=True)
    pistas = []
    for fr0 in pngs:
        for (x0, y0, _a) in det[fr0]:
            tr = [(fr0, x0, y0)]
            vx = vy = 0.0
            fr = fr0
            px, py = x0, y0
            perdidos = 0
            while perdidos <= PERDON:
                fr += 1
                if fr not in det:
                    break
                ex, ey = px + vx, py + vy
                cands = det[fr]
                if not cands:
                    perdidos += 1
                    px, py = ex, ey
                    continue
                mejor = None
                for (x, y, _a2) in cands:
                    dd = (x - ex) ** 2 + (y - ey) ** 2
                    if mejor is None or dd < mejor[0]:
                        mejor = (dd, x, y)
                if mejor[0] > SALTO_MAX ** 2:
                    perdidos += 1
                    px, py = ex, ey
                    continue
                perdidos = 0
                nvx, nvy = mejor[1] - px, mejor[2] - py
                vx = vx * 0.4 + nvx * 0.6
                vy = vy * 0.4 + nvy * 0.6
                px, py = mejor[1], mejor[2]
                tr.append((fr, px, py))
                if len(tr) > 400:
                    break
            if len(tr) >= 30:
                pistas.append(tr)

    pistas.sort(key=lambda t: -len(t))
    print(f'pistas de >= 30 frames: {len(pistas)}')
    for t in pistas[:8]:
        xs = [p[1] for p in t]
        ys = [p[2] for p in t]
        print(f'  n={len(t):3d} f{t[0][0]}-{t[-1][0]} '
              f'X {min(xs):5.0f}..{max(xs):5.0f} Y {min(ys):4.0f}..{max(ys):4.0f}')

    if not pistas:
        print('sin pistas')
        return

    # la mejor pista es la mas larga; ademas busco la de mayor velocidad
    rapida = max(pistas, key=lambda t: (len(t),
                                        sum(abs(t[i + 1][1] - t[i][1])
                                            for i in range(len(t) - 1))))
    print()
    print('=== medidas sobre la pista mas larga ===')
    t = rapida
    vx = np.array([t[i + 1][1] - t[i][1] for i in range(len(t) - 1)])
    vy = np.array([t[i + 1][2] - t[i][2] for i in range(len(t) - 1)])
    print(f'  |dx|: mediana {np.median(np.abs(vx)):.1f}  '
          f'max {np.abs(vx).max():.0f}  media {np.abs(vx).mean():.2f}')
    print(f'  |dy|: mediana {np.median(np.abs(vy)):.1f}  '
          f'max {np.abs(vy).max():.0f}  media {np.abs(vy).mean():.2f}')
    print('  hist |dx|: ' + ' '.join(
        f'{v}:{int((np.abs(vx) == v).sum())}' for v in range(0, 11)))
    print('  hist |dy|: ' + ' '.join(
        f'{v}:{int((np.abs(vy) == v).sum())}' for v in range(0, 11)))

    # rachas de movimiento coherente: el ball va recto, asi que un salto
    # grande es un salto de objeto (o un rebote)
    print()
    print('=== cambios de X grandes (posibles rebotes contra la pista) ===')
    for i in range(len(t) - 1):
        d = t[i + 1][1] - t[i][1]
        if abs(d) >= 8:
            print(f'  f{t[i][0]}  x {t[i][1]:.0f} -> {t[i+1][1]:.0f}  '
                  f'dx {d:+.0f}   y {t[i][2]:.0f}')

    with (OUT / 'pelota_real.csv').open('w', encoding='utf-8') as fh:
        fh.write('frame,x,y\n')
        for fr, x, y in t:
            fh.write(f'{fr},{x:.2f},{y:.2f}\n')
    print(f'\nCSV en {OUT / "pelota_real.csv"}')

    print()
    print('=== trayectoria ===')
    for i, (fr, x, y) in enumerate(t):
        dx = t[i + 1][1] - x if i + 1 < len(t) else 0
        dy = t[i + 1][2] - y if i + 1 < len(t) else 0
        print(f'{fr:6d} {x:6.1f} {y:5.1f} {dx:5.1f} {dy:5.1f}')


if __name__ == '__main__':
    main()
