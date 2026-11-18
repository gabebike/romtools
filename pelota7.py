"""
pelota7.py - El comportamiento de la pelota del ORIGINAL, en m/s reales.

Con la proyeccion ya calibrada (camara_orig.py: camara a 44.71 m de la red,
horizonte en y=-168.1, escala horizontal comprimida) cada posicion de pantalla
se convierte a (x, z) en metros, y cada salto frame a frame a m/s.

La deteccion (amarilla, area 4-22, bbox <= 7) es fiable: 188 frames sin
deteccion de 1801 (10%) y el doble de detecciones son de los jugadores con
raqueta en la mano.

Lo que sale de aqui es lo que hay que imitar:
  - velocidad lateral y en profundidad en cada golpe
  - cuanto dura el vuelo entre rebotes
  - cuantos rebotes hace antes de morir
  - como pierde velocidad (drag)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).parent))
from camara_orig import (z_de_y, px_por_m, X_CENTRO, SEMIANCHO_M,
                         LARGO_M, dentro)

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DIR = Path(r'R:\Documents\Mesen2\LuaScriptData\captura')
OUT = Path(r'R:\Documents\Proyecto predeterminado\romtools')

FPS = 60.0
AREA_MIN, AREA_MAX = 4, 22
BBOX_MAX = 7


def detecta(img):
    r = img[..., 0].astype(np.int16)
    g = img[..., 1].astype(np.int16)
    b = img[..., 2].astype(np.int16)
    m = (b < 70) & (g > 150) & (r > 150)
    lab, nl = ndimage.label(m)
    out = []
    if nl == 0:
        return out
    for i, sl in enumerate(ndimage.find_objects(lab), start=1):
        ys, xs = sl
        if xs.stop - xs.start > BBOX_MAX or ys.stop - ys.start > BBOX_MAX:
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


def a_mundo(px, py):
    """(x lateral, z profundidad, altura relativa) en metros."""
    z = z_de_y(py)
    esc = px_por_m(z)
    x = (px - X_CENTRO) / esc
    return x, z


def main():
    frames = sorted(int(p.stem[1:]) for p in DIR.glob('f*.png')
                    if p.stem[1:].isdigit())
    cand = {}
    for fr in frames:
        cand[fr] = detecta(np.asarray(Image.open(DIR / f'f{fr}.png')
                                     .convert('RGB')))

    # ---- encadenado voraz con tolerancia proporcional
    pistas = []
    for fr0 in frames:
        for (x0, y0, _a) in cand[fr0]:
            tr = [(fr0, x0, y0)]
            vx = vy = 0.0
            fr, px, py = fr0, x0, y0
            while True:
                fr += 1
                if fr not in cand or len(tr) > 400:
                    break
                ex, ey = px + vx, py + vy
                tol = 9.0 + 1.8 * max(abs(vx), abs(vy))
                mejor, dd = None, 1e9
                for (x, y, _ar) in cand[fr]:
                    d = np.hypot(x - ex, y - ey)
                    if d <= tol and d < dd:
                        mejor, dd = (x, y), d
                if mejor is None:
                    break
                vx = 0.4 * vx + 0.6 * (mejor[0] - px)
                vy = 0.4 * vy + 0.6 * (mejor[1] - py)
                px, py = mejor
                tr.append((fr, px, py))
            if len(tr) >= 9:
                pistas.append(tr)

    # quitar subpistas
    pistas.sort(key=lambda t: -len(t))
    final = []
    for t in pistas:
        s = set(p[0] for p in t)
        if any(s <= set(p[0] for p in g) for g in final):
            continue
        final.append(t)
    pistas = final
    print(f'pistas >= 9 frames: {len(pistas)}  '
          f'frames cubiertos {sum(len(t) for t in pistas)}')

    # ---- velocidades en m/s
    vx_all, vz_all, vt_all = [], [], []
    for t in pistas:
        m = [a_mundo(p[1], p[2]) for p in t]
        for i in range(len(t) - 1):
            if t[i + 1][0] != t[i][0] + 1:
                continue
            vx_all.append((m[i + 1][0] - m[i][0]) * FPS)
            vz_all.append((m[i + 1][1] - m[i][1]) * FPS)
            vt_all.append(np.hypot(m[i + 1][0] - m[i][0],
                                   m[i + 1][1] - m[i][1]) * FPS)
    vx, vz, vt = np.array(vx_all), np.array(vz_all), np.array(vt_all)

    def stats(nom, a):
        print(f'  {nom:22s} mediana {np.median(a):6.2f}  '
              f'p25 {np.percentile(a, 25):6.2f}  '
              f'p75 {np.percentile(a, 75):6.2f}  '
              f'p90 {np.percentile(a, 90):6.2f}  '
              f'p99 {np.percentile(a, 99):6.2f}  max {a.max():6.2f}')

    print()
    print(f'saltos frame a frame: {len(vx)}')
    stats('lateral |vx| m/s', np.abs(vx))
    stats('profundidad |vz| m/s', np.abs(vz))
    stats('TOTAL |v| m/s', vt)

    print()
    print('=== histograma velocidad TOTAL (m/s) ===')
    for lo in range(0, 46, 2):
        c = int(((vt >= lo) & (vt < lo + 2)).sum())
        if c:
            print(f'  {lo:2d}-{lo + 2:2d}  {"#" * min(56, c // 3):<56s} {c}')

    print()
    print('=== reparto lateral vs profundidad (|v| por eje) ===')
    tot = np.abs(vx) + np.abs(vz) + 1e-9
    print(f'  el {100 * np.median(np.abs(vx) / tot):.0f}% de la velocidad es '
          f'lateral, el {100 * np.median(np.abs(vz) / tot):.0f}% profundidad')

    # ---- tramos entre cambios de sentido de vz (los rebotes)
    print()
    print('=== duracion de los tramos y rebotes por punto ===')
    resumen = []
    for t in pistas:
        m = [a_mundo(p[1], p[2]) for p in t]
        vz_f, vx_f = [], []
        for i in range(len(t) - 1):
            if t[i + 1][0] != t[i][0] + 1:
                vz_f.append(0.0)
                vx_f.append(0.0)
                continue
            vz_f.append((m[i + 1][1] - m[i][1]) * FPS)
            vx_f.append((m[i + 1][0] - m[i][0]) * FPS)
        if len(vz_f) < 8:
            continue
        cambios = sum(1 for i in range(1, len(vz_f) - 1)
                      if vz_f[i - 1] * vz_f[i] < 0)
        # frames desde el ultimo extremo hasta el final
        resumen.append((t[0][0], t[-1][0], len(t), cambios))
    if resumen:
        print(f'  {len(resumen)} pistas con >= 8 saltos')
        print(f'  rebotes por pista: mediana '
              f'{np.median([r[3] for r in resumen]):.1f}  '
              f'max {max(r[3] for r in resumen)}')

    # ---- arranques: velocidad en el frame siguiente al primer salto grande
    print()
    print('=== velocidad en el primer frame de cada pista (el golpe) ===')
    arranques = []
    for t in pistas:
        if len(t) < 6:
            continue
        m = [a_mundo(p[1], p[2]) for p in t]
        vs = [np.hypot(m[i + 1][0] - m[i][0], m[i + 1][1] - m[i][1]) * FPS
              for i in range(min(6, len(t) - 1)) if t[i + 1][0] == t[i][0] + 1]
        if vs:
            arranques.append(float(np.median(vs)))
    if arranques:
        arranques = np.array(arranques)
        print(f'  n={len(arranques)}  mediana {np.median(arranques):6.2f}  '
              f'p10 {np.percentile(arranques, 10):6.2f}  '
              f'p90 {np.percentile(arranques, 90):6.2f}  '
              f'max {arranques.max():6.2f}')

    # ---- una pista larga, en coordenadas de mundo
    print()
    print('=== una pista completa en coordenadas de mundo ===')
    t = pistas[0]
    m = [a_mundo(p[1], p[2]) for p in t]
    print('  frame      x(m)    z(m)     vx     vz      |v|')
    for i in range(min(120, len(t))):
        if i + 1 < len(t) and t[i + 1][0] == t[i][0] + 1:
            a = (m[i + 1][0] - m[i][0]) * FPS
            b = (m[i + 1][1] - m[i][1]) * FPS
            s = f'{a:7.1f} {b:7.1f} {np.hypot(a, b):7.1f}'
        else:
            s = '      -       -       -'
        print(f'  {t[i][0]:5d} {m[i][0]:8.2f} {m[i][1]:7.2f}  {s}')

    with (OUT / 'pelota_mundo.csv').open('w', encoding='utf-8') as fh:
        fh.write('pista,frame,x_m,z_m,vx_ms,vz_ms\n')
        for k, t in enumerate(pistas):
            m = [a_mundo(p[1], p[2]) for p in t]
            for i in range(len(t)):
                if i + 1 < len(t) and t[i + 1][0] == t[i][0] + 1:
                    fh.write(f'{k},{t[i][0]},{m[i][0]:.3f},{m[i][1]:.3f},'
                             f'{(m[i + 1][0] - m[i][0]) * FPS:.2f},'
                             f'{(m[i + 1][1] - m[i][1]) * FPS:.2f}\n')
                else:
                    fh.write(f'{k},{t[i][0]},{m[i][0]:.3f},{m[i][1]:.3f},,\n')
    print(f'\nCSV en {OUT / "pelota_mundo.csv"}')


if __name__ == '__main__':
    main()