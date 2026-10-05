"""
pelota8.py - Velocidades fiables de la pelota del original.

El problema del intento anterior: la pelota se dibuja en pixeles enteros y el
eje vertical son 3.5..12.6 px/m, asi que 1 px de error son de 4.7 a 17 m/s.
Las diferencias frame a frame son casi todo ruido.

La solucion: en vez de diferenciar, se ajusta una RECTA a z(t) y a x(t) sobre
una ventana deslizante de 11 frames y se toma la pendiente. El error de
cuantizacion promedia y la pendiente vale. Ademas se exige un R2 alto, de
modo que cada velocidad informada viene de un tramo que de verdad es recto
(vuelo sin rebote ni golpe).

Lo que sale es el comportamiento a imitar.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).parent))
from camara_orig import z_de_y, px_por_m, X_CENTRO

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DIR = Path(r'K:\Documents\Mesen2\LuaScriptData\captura')
OUT = Path(r'K:\Documents\Proyecto predeterminado\romtools')

FPS = 60.0
VENTANA = 11
R2_MIN = 0.97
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
        if not (AREA_MIN <= int(sub.sum()) <= AREA_MAX):
            continue
        yy, xx = np.nonzero(sub)
        cx, cy = float(xx.mean() + xs.start), float(yy.mean() + ys.start)
        z = z_de_y(cy)
        if -14.5 <= z <= 14.5 and abs(cx - X_CENTRO) < 130:
            out.append((cx, cy, int(sub.sum())))
    return out


def mundo(px, py):
    z = z_de_y(py)
    return (px - X_CENTRO) / px_por_m(z), z


def pistas_de(cand, frames):
    """Greedy chaining with a velocity predictor."""
    res = []
    for fr0 in frames:
        for (x0, y0, _a) in cand[fr0]:
            tr = [(fr0, x0, y0)]
            vx = vy = 0.0
            fr, px, py = fr0, x0, y0
            while True:
                fr += 1
                if fr not in cand or len(tr) > 300:
                    break
                ex, ey = px + vx, py + vy
                tol = 10.0 + 2.0 * max(abs(vx), abs(vy))
                mejor, dd = None, 1e9
                for (x, y, _a2) in cand[fr]:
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
                res.append(tr)
    res.sort(key=lambda t: -len(t))
    fin = []
    for t in res:
        s = {p[0] for p in t}
        if any(s <= {p[0] for p in g} for g in fin):
            continue
        fin.append(t)
    return fin


def recta(t, v):
    """Least-squares slope, intercept, r2 of v(t)."""
    n = len(t)
    if n < 3:
        return None
    tm = t.mean()
    vm = v.mean()
    sxx = ((t - tm) ** 2).sum()
    if sxx <= 0:
        return None
    m = ((t - tm) * (v - vm)).sum() / sxx
    b = vm - m * tm
    pred = m * t + b
    ss_res = ((v - pred) ** 2).sum()
    ss_tot = ((v - vm) ** 2).sum()
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 1e-12 else 1.0
    return m, b, r2


def main():
    frames = sorted(int(p.stem[1:]) for p in DIR.glob('f*.png')
                    if p.stem[1:].isdigit())
    cand = {}
    for fr in frames:
        cand[fr] = detecta(np.asarray(Image.open(DIR / f'f{fr}.png')
                                     .convert('RGB')))
    print(f'frames {len(frames)}  detecciones '
          f'{sum(len(v) for v in cand.values())}')

    pistas = pistas_de(cand, frames)
    print(f'pistas >= 9 frames: {len(pistas)}  '
          f'frames cubiertos {sum(len(t) for t in pistas)}')

    # ---- sliding-window linear fits
    vel = []
    for t in pistas:
        m = [mundo(p[1], p[2]) for p in t]
        xs = np.array([q[0] for q in m])
        zs = np.array([q[1] for q in m])
        ts = np.array([p[0] for p in t], dtype=float)
        for i in range(len(t) - VENTANA + 1):
            sl = slice(i, i + VENTANA)
            fx = recta(ts[sl], xs[sl])
            fz = recta(ts[sl], zs[sl])
            if fx is None or fz is None:
                continue
            if fx[2] < R2_MIN or fz[2] < R2_MIN:
                continue
            vx = fx[0] * FPS
            vz = fz[0] * FPS
            zc = zs[sl].mean()
            vel.append((vx, vz, np.hypot(vx, vz), zc, t[i][0], i))

    print(f'velocidades fiables (R2>{R2_MIN}, ventana {VENTANA}): {len(vel)}')
    if not vel:
        return
    vx = np.array([v[0] for v in vel])
    vz = np.array([v[1] for v in vel])
    vt = np.array([v[2] for v in vel])

    def st(nom, a):
        print(f'  {nom:26s} mediana {np.median(a):6.2f}  '
              f'p10 {np.percentile(a, 10):6.2f}  '
              f'p25 {np.percentile(a, 25):6.2f}  '
              f'p75 {np.percentile(a, 75):6.2f}  '
              f'p90 {np.percentile(a, 90):6.2f}  '
              f'max {a.max():6.2f}')

    print()
    st('lateral |vx| m/s', np.abs(vx))
    st('profundidad |vz| m/s', np.abs(vz))
    st('TOTAL |v| m/s', vt)

    print()
    print('=== histograma velocidad total (m/s) ===')
    for lo in range(0, 100, 4):
        c = int(((vt >= lo) & (vt < lo + 4)).sum())
        if c:
            print(f'  {lo:3d}-{lo + 4:3d}  {"#" * min(52, c // 3):<52s} {c}')

    # ---- reparto
    print()
    tot = np.abs(vx) + np.abs(vz) + 1e-9
    print(f'  reparto: {100 * np.median(np.abs(vx) / tot):.0f}% lateral, '
          f'{100 * np.median(np.abs(vz) / tot):.0f}% profundidad')

    # ---- por direccion: hacia la red o alejandose
    av = vz > 0
    if av.any():
        print(f'  yendo hacia el jugador de abajo (vz>0): '
              f'{av.sum()} ventanas, |vz| mediana {np.median(vz[av]):.1f}')
        print(f'  yendo hacia el lado lejano  (vz<0): '
              f'{(~av).sum()} ventanas, |vz| mediana '
              f'{np.median(np.abs(vz[~av])):.1f}')

    # ---- trayectorias: agrupar ventanas contiguas en tramos
    print()
    print('=== tramos rectos (un vuelo sin golpe ni rebote) ===')
    tramos = []
    actual = []
    for v in vel:
        if not actual:
            actual = [v]
            continue
        pv = actual[-1]
        # mismo frame +-1 y mismo sentido de profundidad
        if abs(v[5] - pv[5]) <= 1 and (np.sign(v[1]) == np.sign(pv[1])):
            actual.append(v)
        else:
            if len(actual) >= 3:
                tramos.append(actual)
            actual = [v]
    if len(actual) >= 3:
        tramos.append(actual)
    tramos.sort(key=lambda a: -len(a))
    print(f'  {len(tramos)} tramos')
    for tr in tramos[:16]:
        vxm = np.mean([t[0] for t in tr])
        vzm = np.mean([t[1] for t in tr])
        print(f'  f{tr[0][4]}-{tr[-1][4]}  dur {len(tr) * VENTANA:4d} fr  '
              f'vx {vxm:7.2f}  vz {vzm:7.2f}  |v| {np.hypot(vxm, vzm):6.1f}  '
              f'z medio {np.mean([t[3] for t in tr]):6.2f} m')

    # ---- inferir la altura: los rebotes
    print()
    print('=== rebotes (cambio de sentido de vz dentro de una pista) ===')
    for t in pistas:
        m = [mundo(p[1], p[2]) for p in t]
        zs = [q[1] for q in m]
        if len(zs) < 14:
            continue
        ts = np.arange(len(zs), dtype=float)
        # rolling slope over 7 frames
        sl = []
        for i in range(len(zs) - 7):
            f = recta(ts[i:i + 7], np.array(zs[i:i + 7]))
            sl.append(f[0] * FPS if f else 0.0)
        cambios = [i for i in range(1, len(sl) - 1)
                   if sl[i - 1] * sl[i] < 0 and abs(sl[i - 1]) > 4
                   and abs(sl[i]) > 4]
        if not cambios:
            continue
        for i in cambios:
            print(f'  f{t[0][0]:5d}  rebote en z={zs[i]:6.2f} m  '
                  f'vz {sl[i - 1]:7.1f} -> {sl[i]:7.1f} m/s   '
                  f'vx antes {np.mean([q[0] for q in t[max(0, i - 3):i + 3]]) * 0 + 0:5.1f}')

    with (OUT / 'velocidades_orig.csv').open('w', encoding='utf-8') as fh:
        fh.write('frame,ventana,vx_ms,vz_ms,v_ms,z_medio\n')
        for v in vel:
            fh.write(f'{v[4]},{VENTANA},{v[0]:.2f},{v[1]:.2f},'
                     f'{v[2]:.2f},{v[3]:.3f}\n')
    print(f'\nCSV en {OUT / "velocidades_orig.csv"}')


if __name__ == '__main__':
    main()