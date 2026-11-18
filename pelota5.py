"""
pelota5.py - La pelota del ORIGINAL en m/s, con la camara ya calibrada.

Este es el instrumento que hace falta para clonar la fisica sin tener los
coeficientes del ROM: se mide el COMPORTAMIENTO (velocidad, duracion del
vuelo, rebotes, perdida de velocidad) en unidades reales.

La calibracion de camara_orig.py es lo que convierte px/frame en m/s. Sin ella
los "2..15 px/frame" no significan nada.

Deteccion: negro puro (0,0,0) puro, area 3..20 px, dentro de la pista. Los
jugadores son negros pero de 19-27 px. El problema clasico es que en muchos
frames hay varias detecciones; aqui se encadena con velocidad constante
predicha y tolerancia ajustada al error medido de cuantizacion.

Salida: pelota_orig.csv con las pistas en m/s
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

AREA_MIN, AREA_MAX = 3, 20
TOL_BASE = 7.0
TOL_K = 1.6          # tolerancia por px/frame de velocidad
MIN_TRACK = 14


def dentro(x, y):
    if not (Y_FAR - 3 <= y <= Y_NEAR + 3):
        return False
    return (X0_IZQ + PENDIENTE * (y - Y0) - 3 <= x <=
            X0_DER + PENDIENTE * (y - Y0) + 3)


def blobs_negros(img):
    neg = np.all(img == 0, axis=2)
    lab, n = ndimage.label(neg)
    out = []
    if n == 0:
        return out
    objs = ndimage.find_objects(lab)
    for i, sl in enumerate(objs, start=1):
        ys, xs = sl
        h, w = ys.stop - ys.start, xs.stop - xs.start
        if w > 10 or h > 9:
            continue
        m = lab[sl] == i
        area = int(m.sum())
        if not (AREA_MIN <= area <= AREA_MAX):
            continue
        yy, xx = np.nonzero(m)
        cx = float(xx.mean() + xs.start)
        cy = float(yy.mean() + ys.start)
        if not dentro(cx, cy):
            continue
        out.append((cx, cy, area))
    return out


def main():
    frames = sorted(int(p.stem[1:]) for p in DIR.glob('f*.png')
                    if p.stem[1:].isdigit())
    print(f'capturas: {len(frames)}  f{frames[0]}..f{frames[-1]}')

    cand = {}
    for fr in frames:
        img = np.asarray(Image.open(DIR / f'f{fr}.png').convert('RGB'))
        cand[fr] = blobs_negros(img)
    tot = sum(len(v) for v in cand.values())
    vacios = sum(1 for v in cand.values() if not v)
    print(f'detecciones: {tot} en {len(cand)} frames '
          f'({vacios} frames sin ninguna)')
    multi = sum(1 for v in cand.values() if len(v) > 1)
    print(f'frames con mas de una deteccion: {multi} '
          f'({100 * multi / len(cand):.0f}%)')

    # ---- encadenado con velocidad constante predicha
    pistas = []
    for fr0 in frames:
        for (x0, y0, _a) in cand[fr0]:
            tr = [(fr0, x0, y0)]
            vx = vy = None
            fr, px, py = fr0, x0, y0
            while True:
                fr += 1
                if fr not in cand:
                    break
                ex = px + (vx or 0.0)
                ey = py + (vy or 0.0)
                tol = TOL_BASE + TOL_K * max(abs(vx or 0.0), abs(vy or 0.0))
                mejor, dd_best = None, 1e9
                for (x, y, _ar) in cand[fr]:
                    dd = np.hypot(x - ex, y - ey)
                    if dd <= tol and dd < dd_best:
                        mejor, dd_best = (x, y), dd
                if mejor is None:
                    break
                nvx, nvy = mejor[0] - px, mejor[1] - py
                vx = nvx if vx is None else 0.35 * vx + 0.65 * nvx
                vy = nvy if vy is None else 0.35 * vy + 0.65 * nvy
                px, py = mejor
                tr.append((fr, px, py))
                if len(tr) > 400:
                    break
            if len(tr) >= MIN_TRACK:
                pistas.append(tr)

    # quitar subpistas contenidas en otras
    pistas.sort(key=lambda t: -len(t))
    final = []
    for t in pistas:
        s = set(p[0] for p in t)
        if any(s <= set(p[0] for p in g) for g in final):
            continue
        final.append(t)
    pistas = final
    print(f'pistas de >= {MIN_TRACK} frames: {len(pistas)}  '
          f'(mas larga {len(pistas[0]) if pistas else 0})')

    if not pistas:
        print('sin pistas: revisar la deteccion')
        return

    # ---- convertir a m/s
    filas = []
    for t in pistas:
        for i in range(len(t) - 1):
            f0, x0, y0 = t[i]
            f1, x1, y1 = t[i + 1]
            if f1 != f0 + 1:
                continue
            escala = px_por_m(0.5 * (y0 + y1))
            filas.append((f0, (x1 - x0) / escala * FPS,
                          (y1 - y0) * FPS / 6.65, y0, x0))

    arr = np.array([(a, b, c) for a, b, c, _d, _e in filas])
    vx = arr[:, 1]
    vy = arr[:, 2]
    print()
    print(f'saltos frame a frame: {len(arr)}')
    print(f'  |vx| m/s : mediana {np.median(np.abs(vx)):5.2f}  '
          f'media {np.abs(vx).mean():5.2f}  '
          f'p90 {np.percentile(np.abs(vx), 90):5.2f}  '
          f'max {np.abs(vx).max():5.2f}')
    print(f'  |vy| m/s : mediana {np.median(np.abs(vy)):5.2f}  '
          f'max {np.abs(vy).max():5.2f}')
    print()
    print('=== histograma de |vx| en m/s ===')
    for lo in range(0, 46, 2):
        n = int(((np.abs(vx) >= lo) & (np.abs(vx) < lo + 2)).sum())
        if n:
            print(f'  {lo:2d}-{lo + 2:2d} m/s  {"#" * min(60, n // 4):<60s} {n}')

    # ---- deceleracion dentro de cada pista
    print()
    print('=== perda de velocidad durante el vuelo (|vx| al principio vs al final) ===')
    for t in pistas[:12]:
        vs = []
        for i in range(len(t) - 1):
            f0, x0, y0 = t[i]
            f1, x1, y1 = t[i + 1]
            if f1 != f0 + 1:
                continue
            escala = px_por_m(0.5 * (y0 + y1))
            vs.append((x1 - x0) / escala * FPS)
        if len(vs) < 8:
            continue
        m = len(vs) // 5
        ini = np.median(vs[:m])
        fin = np.median(vs[-m:])
        print(f'  f{t[0][0]}-{t[-1][0]} ({len(t):3d} fr)  '
              f'|vx| inicio {ini:6.2f}  final {fin:6.2f}  '
              f'ratio {fin / ini if ini else 0:5.2f}')

    # ---- guardar
    with (OUT / 'pelota_orig.csv').open('w', encoding='utf-8') as fh:
        fh.write('pista,frame,x_px,y_px,vx_ms,vy_ms\n')
        for k, t in enumerate(pistas):
            for i in range(len(t)):
                f, x, y = t[i]
                vxs = vys = ''
                if i + 1 < len(t) and t[i + 1][0] == f + 1:
                    escala = px_por_m(0.5 * (y + t[i + 1][2]))
                    vxs = f'{(t[i + 1][1] - x) / escala * FPS:.2f}'
                    vys = f'{(t[i + 1][2] - y) * FPS / 6.65:.2f}'
                fh.write(f'{k},{f},{x:.1f},{y:.1f},{vxs},{vys}\n')
    print(f'\nCSV en {OUT / "pelota_orig.csv"}')


if __name__ == '__main__':
    main()