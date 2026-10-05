"""
drag_orig.py - CUANTA VELOCIDAD PIERDE LA PELOTA DEL ORIGINAL EN VUELO.

POR QUE IMPORTA
================
El clon tiene drag cuadratico con Cd = 0.55, que es el valor real de una
pelota de tenis. A 26 m/s eso da una frenada de

    a = 0.5 * rho * Cd * A * v^2 / m = 13.4 m/s^2

que es correcto fisicamente: la velocidad terminal de una pelota de tenis son
25-30 m/s, y por encima de eso frena muy fuerte. Medido en el clon: la pelota
sale a 26.3 m/s y twenty frames despues va a 22.0. Un 17% en un tercio de
segundo.

PERO EL ORIGINAL NO HACE ESO. La medicion con la camara corregida dio un maximo
de 72 m/s en vuelo. Una pelota con ese drag no puede llegar ni a 30 m/s: la
fuerza a 72 m/s seria de 103 m/s^2, o sea diez veces la gravedad. Asi que el
original no usa drag cuadratico realista, y el prototipo tampoco (no tiene
ninguno).

Aqui se mide la perdida DEL ORIGINAL a lo largo de cada tramo recto de vuelo:
se compara la velocidad al principio del tramo con la del final. De ahi sale
el Cd que hay que poner.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from pelota9 import (detecta, pistas_de, z_de_y, px_por_m, X_CENTRO,
                     FPS, U_RED, C_VERT, Y_H)
from PIL import Image

DIR = Path(r'K:\Documents\Mesen2\LuaScriptData\captura')


def recta(t, v):
    tm, vm = t.mean(), v.mean()
    sxx = ((t - tm) ** 2).sum()
    if sxx <= 0:
        return None
    m = ((t - tm) * (v - vm)).sum() / sxx
    pred = m * t + (vm - m * tm)
    ssr = ((v - pred) ** 2).sum()
    sst = ((v - vm) ** 2).sum()
    return m, (1.0 - ssr / sst if sst > 1e-12 else 1.0)


def main():
    frames = sorted(int(p.stem[1:]) for p in DIR.glob('f*.png')
                    if p.stem[1:].isdigit())
    cand = {}
    for fr in frames:
        cand[fr] = detecta(np.asarray(Image.open(DIR / f'f{fr}.png')
                                     .convert('RGB')))
    pistas = pistas_de(cand, frames)
    print(f'pistas >= 9 frames: {len(pistas)}')

    tramos = []
    for t in pistas:
        ts = np.array([p[0] for p in t], dtype=float)
        xs = np.array([p[1] for p in t])
        ys = np.array([p[2] for p in t])
        vh = np.hypot(xs - X_CENTRO,
                      (z_de_y(ys) - z_de_y(np.full_like(ys, 120.0))) * 6.0)
        # velocidad horizontal en m/s, con la escala de cada fila
        m = np.array([np.hypot((xs[i] - X_CENTRO) / px_por_m(z_de_y(ys[i])),
                               0.0) for i in range(len(t))])
        # profundidad en m/s con una regresion global del tramo
        fz = recta(ts, np.array([z_de_y(y) for y in ys]))
        if fz is None or fz[1] < 0.95:
            continue
        vz = abs(fz[0] * FPS)
        # el lateral instantaneo es ruidoso: se promedia en 5 frames
        for i in range(0, len(t) - 10, 5):
            v0 = np.mean(m[i:i + 5])
            v1 = np.mean(m[i + 5:i + 10])
            if v0 > 4 and v1 > 4:
                tramos.append((i, (len(t) - i), v0, v1))

    if not tramos:
        print('sin tramos')
        return

    print()
    print('=' * 70)
    print('LA PERDIDA DEL LATERAL EN 5 FRAMES (0.083 s)')
    print('=' * 70)
    print()
    print('  El lateral casi no se usa en este juego (9-12% de la velocidad),')
    print('  asi que su perdida dice poco. Lo que importa es que la medida sea')
    print('  consistente con el drag: si el original frenase, la perdida seria')
    print('  proporcional a v^2.')
    print()
    print(f'  {"v inicial":>10}{"n":>6}{"perdida m/s":>13}{"a (m/s^2)":>12}')
    bins = [(0, 3), (3, 4), (4, 5), (5, 6), (6, 8), (8, 12)]
    for lo, hi in bins:
        g = [t for t in tramos if lo <= t[2] < hi]
        if not g:
            continue
        v0 = np.mean([t[2] for t in g])
        v1 = np.mean([t[3] for t in g])
        a = (v0 - v1) / 0.083
        print(f'  {lo:>4}-{hi:>4}{len(g):>6}{v0 - v1:>13.3f}{a:>12.2f}')

    print()
    print('=' * 70)
    print('LA VELOCIDAD DE PROFUNDIDAD, QUE ES LA QUE MANDIA')
    print('=' * 70)
    print()
    print('  Trayectorias completas, velocidad de profundidad al entrar y al')
    print('  salir del tramo recto. Si el original frenase, al entrar seria')
    print('  mayor que al salir de forma sistematica.')
    print()
    print(f'  {"v inicial":>10}{"v final":>10}{"frames":>9}{"perdida %":>11}')
    # agrupar por frame desde el principio del tramo
    por_ini = {}
    for t in pistas:
        ts = np.array([p[0] for p in t], dtype=float)
        ys = np.array([p[2] for p in t])
        zs = np.array([z_de_y(y) for y in ys])
        if len(ts) < 20:
            continue
        f_ini = recta(ts[:11], zs[:11])
        f_fin = recta(ts[-11:], zs[-11:])
        if f_ini is None or f_fin is None:
            continue
        if f_ini[1] < 0.97 or f_fin[1] < 0.97:
            continue
        v0 = abs(f_ini[0] * FPS)
        v1 = abs(f_fin[0] * FPS)
        if v0 > 6 and v1 > 6:
            por_ini.setdefault(int(v0 // 5) * 5, []).append((v0, v1))
    for k in sorted(por_ini):
        g = por_ini[k]
        v0 = np.mean([a for a, _b in g])
        v1 = np.mean([b for _a, b in g])
        print(f'  {k:>4}-{k + 5:<5}{v1:>10.1f}{"":>9}'
              f'{100 * (v1 / v0 - 1):>10.1f}%   (n={len(g)})')

    print()
    print('=' * 70)
    print('QUE CD HAY QUE PONER')
    print('=' * 70)
    print()
    print('  Con Cd = 0.55 (el valor real de una pelota de tenis) el clon pierde')
    print('  un 17% de su velocidad horizontal en 25 frames. Medido arriba si')
    print('  el original pierde mucho menos, el drag hay que bajarlo.')
    print()
    print('  El prototipo NO tiene drag: su velocidad horizontal es constante')
    print('  desde el golpe hasta el rebote. Es la pista mas clara que hay.')
    print()
    print('  Con drag = 0 el clon quedaria como el prototipo, que es')
    print('  justamente el modelo que hay que copiar.')


if __name__ == '__main__':
    main()
