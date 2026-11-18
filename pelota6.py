"""
pelota6.py - MEDICION REAL del comportamiento de la pelota del original.

Que es lo que hace falta para clonar su fisica.

El hallazgo que lo desbloquea: la pelota NO es negra. Es un blob AMARILLO de
area ~12 px. Los tres rastreadores anteriores buscaban negro puro y se
quedaban pegados a las raquetas y las sombras (94% de frames con mas de una
deteccion, pistas con velocidad 0).

    (189, 173, 0)   color base, area 11-14, presente en casi todos los frames
    (255, 239, 66)  variante clara
    (239, 222, 49)  variante clara

Criterio: B<70, G>150, R>150. Explica los tonos de piel (206,140,82),
cabello (181,115,41), etc., que tienen G por debajo de 150 o B muy alto.

Con la camara ya calibrada (camara_orig.py) cada salto frame a frame se
convierte a m/s reales.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).parent))
from camara_orig import (Y_FAR, Y_NEAR, Y0, X0_IZQ, X0_DER, PENDIENTE,
                         px_por_m)

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DIR = Path(r'R:\Documents\Mesen2\LuaScriptData\captura')
OUT = Path(r'R:\Documents\Proyecto predeterminado\romtools')

FPS = 60.0
PX_M_VERT = 6.65         # px por metro en el eje vertical (linea de fondo a linea)
AREA_MIN, AREA_MAX = 4, 22
BBOX_MAX = 7


def es_amarilla(img):
    r = img[..., 0].astype(np.int16)
    g = img[..., 1].astype(np.int16)
    b = img[..., 2].astype(np.int16)
    return (b < 70) & (g > 150) & (r > 150)


def dentro(x, y):
    if not (Y_FAR - 6 <= y <= Y_NEAR + 6):
        return False
    return (X0_IZQ + PENDIENTE * (y - Y0) - 6 <= x <=
            X0_DER + PENDIENTE * (y - Y0) + 6)


def detecta(img):
    m = es_amarilla(img)
    lab, nl = ndimage.label(m)
    out = []
    if nl == 0:
        return out
    for i, sl in enumerate(ndimage.find_objects(lab), start=1):
        ys, xs = sl
        w, h = xs.stop - xs.start, ys.stop - ys.start
        if w > BBOX_MAX or h > BBOX_MAX:
            continue
        sub = lab[sl] == i
        area = int(sub.sum())
        if not (AREA_MIN <= area <= AREA_MAX):
            continue
        yy, xx = np.nonzero(sub)
        cx, cy = float(xx.mean() + xs.start), float(yy.mean() + ys.start)
        if dentro(cx, cy):
            out.append((cx, cy, area))
    return out


def main():
    frames = sorted(int(p.stem[1:]) for p in DIR.glob('f*.png')
                    if p.stem[1:].isdigit())
    cand = {}
    for fr in frames:
        cand[fr] = detecta(np.asarray(Image.open(DIR / f'f{fr}.png')
                                     .convert('RGB')))
    n = sum(len(v) for v in cand.values())
    vacios = sum(1 for v in cand.values() if not v)
    multi = sum(1 for v in cand.values() if len(v) > 1)
    print(f'frames: {len(cand)}  detecciones: {n}  '
          f'sin deteccion: {vacios}  con >1: {multi}')

    # ---- pistas: se encadena por proximidad, la pelota casi nunca esta
    # ---- duplicada, asi que el encadenado mas simple ya funciona
    pistas = []
    for fr0 in frames:
        for (x0, y0, _a) in cand[fr0]:
            pistas.append([(fr0, x0, y0)])
    pistas.sort()
    # encadenar: si el ultimo punto de una pista y el primero de otra estan
    # en frames contiguos y a menos de 12 px, se unen
    fin = {}
    for i, p in enumerate(pistas):
        fin[i] = i
    unido = [False] * len(pistas)

    def find(a):
        while fin[a] != a:
            fin[a] = fin[fin[a]]
            a = fin[a]
        return a

    for i in range(len(pistas)):
        ri = find(i)
        if unido[ri]:
            continue
        while True:
            ultimo = pistas[ri][-1]
            mejor = None
            for j in range(len(pistas)):
                if find(j) == ri:
                    continue
                primero = pistas[j][0]
                if primero[0] != ultimo[0] + 1:
                    continue
                d = np.hypot(primero[1] - ultimo[1], primero[2] - ultimo[2])
                if d <= 14 and (mejor is None or d < mejor[0]):
                    mejor = (d, j)
            if mejor is None:
                break
            rj = find(mejor[1])
            if unido[rj]:
                break
            pistas[ri] = pistas[ri] + pistas[rj]
            fin[rj] = ri
            unido[rj] = True
            if len(pistas[ri]) > 500:
                break

    pistas = [p for i, p in enumerate(pistas) if find(i) == i and len(p) >= 10]
    pistas.sort(key=lambda t: -len(t))
    print(f'pistas de >= 10 frames: {len(pistas)}  '
          f'mas larga {len(pistas[0]) if pistas else 0}  '
          f'total frames {sum(len(t) for t in pistas)}')
    for t in pistas[:8]:
        print(f'   f{t[0][0]}-{t[-1][0]} ({len(t):3d})  '
              f'x {min(p[1] for p in t):5.0f}..{max(p[1] for p in t):5.0f}  '
              f'y {min(p[2] for p in t):5.0f}..{max(p[2] for p in t):5.0f}')

    if not pistas:
        return

    # ---- velocidades en m/s
    saltos = []
    for t in pistas:
        for i in range(len(t) - 1):
            f0, x0, y0 = t[i]
            f1, x1, y1 = t[i + 1]
            if f1 != f0 + 1:
                continue
            esc = px_por_m(0.5 * (y0 + y1))
            saltos.append(((x1 - x0) / esc * FPS,
                           (y1 - y0) * FPS / PX_M_VERT))

    vx = np.array([s[0] for s in saltos])
    vy = np.array([s[1] for s in saltos])
    print()
    print(f'saltos frame a frame: {len(saltos)}')
    print(f'  |vx| m/s  mediana {np.median(np.abs(vx)):5.2f}  '
          f'p75 {np.percentile(np.abs(vx), 75):5.2f}  '
          f'p90 {np.percentile(np.abs(vx), 90):5.2f}  '
          f'p99 {np.percentile(np.abs(vx), 99):5.2f}  '
          f'max {np.abs(vx).max():5.2f}')
    print(f'  |vy| m/s  mediana {np.median(np.abs(vy)):5.2f}  '
          f'p90 {np.percentile(np.abs(vy), 90):5.2f}  '
          f'max {np.abs(vy).max():5.2f}')
    print()
    print('=== histograma |vx| (m/s) ===')
    for lo in range(0, 42, 2):
        c = int(((np.abs(vx) >= lo) & (np.abs(vx) < lo + 2)).sum())
        if c:
            print(f'  {lo:2d}-{lo + 2:2d}  {"#" * min(56, c // 2):<56s} {c}')

    # ---- velocidad total
    vt = np.hypot(vx, vy)
    print()
    print(f'  velocidad TOTAL m/s  mediana {np.median(vt):5.2f}  '
          f'p90 {np.percentile(vt, 90):5.2f}  max {vt.max():5.2f}')

    # ---- duracion de los tramos entre cambios de sentido (rebotes)
    print()
    print('=== segmentos entre cambios de sentido de vy (rebotes) ===')
    for t in pistas[:14]:
        segs = []
        vyv = []
        for i in range(len(t) - 1):
            f0, x0, y0 = t[i]
            f1, x1, y1 = t[i + 1]
            if f1 != f0 + 1:
                continue
            vyv.append(((y1 - y0), (x1 - x0) / px_por_m(0.5 * (y0 + y1)) * FPS))
        if len(vyv) < 8:
            continue
        actual = 0
        for i in range(1, len(vyv) - 1):
            if vyv[i - 1][0] * vyv[i][0] < 0:
                if actual >= 5:
                    segs.append(actual)
                actual = 0
            actual += 1
        if actual >= 5:
            segs.append(actual)
        if segs:
            print(f'  f{t[0][0]}-{t[-1][0]}: duraciones de tramo (frames) '
                  f'{segs}   vx medios '
                  f'{[round(float(np.mean([s[1] for s in vyv[max(0,i-2):i+3]])), 1) for i in range(2, len(vyv) - 2, max(1, len(vyv) // 4))][:6]}')

    # ----Excerpto de una pista completa
    print()
    print('=== una pista completa, frame a frame ===')
    t = pistas[0]
    print('  frame     x      y     vx m/s   vy m/s')
    for i in range(min(90, len(t))):
        f, x, y = t[i]
        if i + 1 < len(t) and t[i + 1][0] == f + 1:
            esc = px_por_m(0.5 * (y + t[i + 1][2]))
            a = (t[i + 1][1] - x) / esc * FPS
            b = (t[i + 1][2] - y) * FPS / PX_M_VERT
            s = f'{a:8.2f} {b:8.2f}'
        else:
            s = '        -        -'
        print(f'  {f:5d} {x:6.1f} {y:6.1f}  {s}')

    with (OUT / 'pelota_orig.csv').open('w', encoding='utf-8') as fh:
        fh.write('pista,frame,x_px,y_px,vx_ms,vy_ms\n')
        for k, t in enumerate(pistas):
            for i in range(len(t)):
                f, x, y = t[i]
                if i + 1 < len(t) and t[i + 1][0] == f + 1:
                    esc = px_por_m(0.5 * (y + t[i + 1][2]))
                    fh.write(f'{k},{f},{x:.1f},{y:.1f},'
                             f'{(t[i + 1][1] - x) / esc * FPS:.2f},'
                             f'{(t[i + 1][2] - y) * FPS / PX_M_VERT:.2f}\n')
                else:
                    fh.write(f'{k},{f},{x:.1f},{y:.1f},,\n')
    print(f'\nCSV en {OUT / "pelota_orig.csv"}')


if __name__ == '__main__':
    main()