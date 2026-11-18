"""
vuelo.py - Medir el modelo de vuelo de la pelota en las 1800 capturas.
--
La pelota es un punto de 1-3 pixeles, asi que se detecta por DIFERENCIA entre
frames (el resto de la imagen apenas cambia) y se sigue con velocidad
constante. Un tracker de este tipo ya dio una pista limpia de 90 frames:
    (162,88) (166,92) (169,96) (175,100) (172,100) (174,103) (176,106) ...
con dx ~ +2.5 px/frame decreciente y dy acelerando: la firma clasica de
vuelo con rozamiento y gravedad.

De ahi sale lo que necesita el clon:
  - velocidad horizontal inicial y su caida por frame (rozamiento),
  - incremento de la velocidad vertical por frame (gravedad),
  - y el comportamiento en los rebotes.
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

AREA_MIN, AREA_MAX = 1, 6
PISTA = (6, 250, 44, 214)
DIST_MAX = 18
MIN_TRACK = 30


def blobs(dif):
    m = np.zeros(dif.shape, dtype=bool)
    m[PISTA[2]:PISTA[3], PISTA[0]:PISTA[1]] = (dif > 60)[
        PISTA[2]:PISTA[3], PISTA[0]:PISTA[1]]
    lab, n = ndimage.label(m)
    out = []
    for i in range(1, n + 1):
        ys, xs = np.where(lab == i)
        if not (AREA_MIN <= len(xs) <= AREA_MAX):
            continue
        if (xs.max() - xs.min()) > 6 or (ys.max() - ys.min()) > 5:
            continue
        out.append((float(xs.mean()), float(ys.mean()), len(xs)))
    return out


def main():
    pngs = sorted(int(p.stem[1:]) for p in DIR.glob('f*.png') if p.stem[1:].isdigit())
    print(f'capturas: {len(pngs)}')
    det = {}
    previa = None
    for fr in pngs:
        a = np.asarray(Image.open(DIR / f'f{fr}.png').convert('RGB'),
                       dtype=np.int16)
        if previa is None:
            previa = a
            det[fr] = []
            continue
        det[fr] = blobs(np.abs(a - previa).sum(axis=2))
        previa = a
    print(f'blobs por frame: media '
          f'{sum(len(v) for v in det.values())/len(pngs):.1f}')

    # ---- rastreo
    pistas = []
    for fr0 in pngs:
        for (x0, y0, _a) in det[fr0]:
            tr = [(fr0, x0, y0)]
            vx = vy = 0.0
            fr, px, py = fr0, x0, y0
            while len(tr) < 400:
                fr += 1
                if fr not in det:
                    break
                ex, ey = px + vx, py + vy
                cands = det[fr]
                if not cands:
                    break
                mejor = None
                for (x, y, _a2) in cands:
                    dd = (x - ex) ** 2 + (y - ey) ** 2
                    if mejor is None or dd < mejor[0]:
                        mejor = (dd, x, y)
                if mejor[0] > DIST_MAX ** 2:
                    break
                nvx, nvy = mejor[1] - px, mejor[2] - py
                vx = vx * 0.45 + nvx * 0.55
                vy = vy * 0.45 + nvy * 0.55
                px, py = mejor[1], mejor[2]
                tr.append((fr, px, py))
            if len(tr) >= MIN_TRACK:
                pistas.append(tr)

    pistas.sort(key=lambda t: -len(t))
    print(f'pistas de >= {MIN_TRACK} frames: {len(pistas)}')

    # ---- quedarse con las pistas que realmente se mueven (la pelota vuela;
    #      un jugador quieto o un objeto fijo daria una pista de 400 frames
    #      con velocidad ~0)
    movers = []
    for t in pistas:
        v = [abs(t[i + 1][1] - t[i][1]) + abs(t[i + 1][2] - t[i][2])
             for i in range(len(t) - 1)]
        if sum(v) / len(v) > 1.0:
            movers.append((sum(v) / len(v), t))
    movers.sort(reverse=True)
    print(f'pistas en movimiento real: {len(movers)}')
    for v, t in movers[:8]:
        xs = [p[1] for p in t]
        ys = [p[2] for p in t]
        print(f'  v={v:5.2f} n={len(t):3d} f{t[0][0]}-{t[-1][0]} '
              f'X {min(xs):5.0f}..{max(xs):5.0f} Y {min(ys):4.0f}..{max(ys):4.0f}')

    if not movers:
        print('sin pistas en movimiento')
        return

    # ---- estadisticas de todos los tramos de vuelo
    print()
    print('=== modelo de vuelo (todas las pistas en movimiento) ===')
    # velocidad horizontal: se promedia por "distancia a la camara" usando la Y
    dx_all, dy_all = [], []
    trayectorias = []
    for _v, t in movers:
        d = [(t[i + 1][1] - t[i][1], t[i + 1][2] - t[i][2])
             for i in range(len(t) - 1)]
        dx_all.extend(x for x, _ in d)
        dy_all.extend(y for _, y in d)
        trayectorias.append(t)
    dx = np.array(dx_all)
    dy = np.array(dy_all)
    print(f'  |dx|: mediana {np.median(np.abs(dx)):.2f}  '
          f'media {np.abs(dx).mean():.2f}  max {np.abs(dx).max():.0f}')
    print(f'  |dy|: mediana {np.median(np.abs(dy)):.2f}  '
          f'media {np.abs(dy).mean():.2f}  max {np.abs(dy).max():.0f}')
    print('  hist |dx|: ' + ' '.join(
        f'{v}:{int((np.abs(dx) == v).sum())}' for v in range(0, 13)))
    print('  hist |dy|: ' + ' '.join(
        f'{v}:{int((np.abs(dy) == v).sum())}' for v in range(0, 13)))

    # ---- dentro de un vuelo: dx decrece? dy2 constante?
    print()
    print('=== dentro de los 6 vuelos mas largos ===')
    for _v, t in movers[:6]:
        print(f'  --- f{t[0][0]}-{t[-1][0]} ({len(t)} frames) ---')
        print('     x: ' + ' '.join(f'{p[1]:5.0f}' for p in t[:46]))
        print('     y: ' + ' '.join(f'{p[2]:5.0f}' for p in t[:46]))
        ddx = [t[i + 1][1] - t[i][1] for i in range(len(t) - 1)]
        ddy = [t[i + 1][2] - t[i][2] for i in range(len(t) - 1)]
        print('    dx: ' + ' '.join(f'{v:5.1f}' for v in ddx[:46]))
        print('    dy: ' + ' '.join(f'{v:5.1f}' for v in ddy[:46]))
        # segunda diferencia de y
        if len(ddy) > 3:
            d2 = [ddy[i + 1] - ddy[i] for i in range(len(ddy) - 1)]
            print('   d2y: ' + ' '.join(f'{v:5.1f}' for v in d2[:46]))

    with (OUT / 'vuelos.csv').open('w', encoding='utf-8') as fh:
        fh.write('pista,frame,x,y,dx,dy\n')
        for k, (_v, t) in enumerate(movers[:12]):
            for i, (fr, x, y) in enumerate(t):
                ddx = t[i + 1][1] - x if i + 1 < len(t) else 0
                ddy = t[i + 1][2] - y if i + 1 < len(t) else 0
                fh.write(f'{k},{fr},{x:.1f},{y:.1f},{ddx:.1f},{ddy:.1f}\n')
    print(f'\nCSV en {OUT / "vuelos.csv"}')


if __name__ == '__main__':
    main()
