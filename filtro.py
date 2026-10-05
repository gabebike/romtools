"""
filtro.py - Barrer filtros de deteccion para aislar la PELOTA.
--
La pelota observada en el frame 3000: negro puro (0,0,0), n=11, bbox 5x3,
centro (138,122). Los jugadores son negros pero n=19-27. Con un filtro bien
puesto, la MAYORIA de los frames deben tener exactamente UNA deteccion (la
pelota). El criterio de calidad es ese porcentaje.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DIR = Path(r'K:\Documents\Mesen2\LuaScriptData\captura')
PISTA = (6, 250, 44, 214)


def blobs(a, amin, amax, bw, bh):
    mask = np.all(a == (0, 0, 0), axis=2)
    m = np.zeros_like(mask)
    m[PISTA[2]:PISTA[3], PISTA[0]:PISTA[1]] = mask[PISTA[2]:PISTA[3], PISTA[0]:PISTA[1]]
    lab, n = ndimage.label(m)
    out = []
    for i in range(1, n + 1):
        ys, xs = np.where(lab == i)
        if not (amin <= len(xs) <= amax):
            continue
        if (xs.max() - xs.min()) > bw or (ys.max() - ys.min()) > bh:
            continue
        out.append((float(xs.mean()), float(ys.mean()), len(xs)))
    return out


def main():
    pngs = sorted(int(p.stem[1:]) for p in DIR.glob('f*.png') if p.stem[1:].isdigit())
    # muestra de 260 frames para que el barrido sea rapido
    paso = max(1, len(pngs) // 260)
    sel = pngs[::paso]
    print(f'muestra: {len(sel)} frames de {len(pngs)}')
    imgs = [np.asarray(Image.open(DIR / f'f{f}.png').convert('RGB')) for f in sel]

    print()
    print(f"{'area':>10} {'bbox':>8} {'1 det':>8} {'0 det':>8} "
          f"{'varias':>8} {'% limpio':>9}")
    mejor = None
    for amin, amax in ((5, 18), (8, 14), (9, 13), (10, 12), (8, 16), (6, 16)):
        for bw, bh in ((6, 4), (7, 5), (9, 6), (10, 8), (12, 9)):
            u = v = z = 0
            for a in imgs:
                b = blobs(a, amin, amax, bw, bh)
                if len(b) == 1:
                    u += 1
                elif len(b) == 0:
                    z += 1
                else:
                    v += 1
            pct = 100 * u / len(imgs)
            print(f'{amin:4d}-{amax:<5d} {bw:3d}x{bh:<4d} {u:8d} {z:8d} '
                  f'{v:8d} {pct:8.1f}%')
            if mejor is None or pct > mejor[0]:
                mejor = (pct, amin, amax, bw, bh)
    print()
    print(f'MEJOR: {mejor[0]:.1f}% con area {mejor[1]}-{mejor[2]} '
          f'bbox {mejor[3]}x{mejor[4]}')

    # con ese filtro, ver la trayectoria
    pct, amin, amax, bw, bh = mejor
    print()
    print('=== deteccion con el mejor filtro ===')
    pos = {}
    multi = []
    for f, a in zip(sel, imgs):
        b = blobs(a, amin, amax, bw, bh)
        if len(b) == 1:
            pos[f] = b[0]
        elif len(b) > 1:
            multi.append((f, b))
    print(f'  frames con 1 deteccion: {len(pos)} de {len(sel)}')
    fs = sorted(pos)
    if fs:
        xs = [pos[f][0] for f in fs]
        ys = [pos[f][1] for f in fs]
        print(f'  X {min(xs):.0f}..{max(xs):.0f}  Y {min(ys):.0f}..{max(ys):.0f}')
        print('  areas: ' + ' '.join(
            str(sorted({pos[f][2] for f in fs}))[:80]))

    # desplazamiento entre frames consecutivos con deteccion unica
    muestras = []
    for i in range(len(fs) - 1):
        fa, fb = fs[i], fs[i + 1]
        if fb != fa + 1:
            continue
        dx = pos[fb][0] - pos[fa][0]
        dy = pos[fb][1] - pos[fa][1]
        if abs(dx) <= 16 and abs(dy) <= 16:
            muestras.append((fa, pos[fa][0], pos[fa][1], dx, dy))
    print(f'  muestras limpias de desplazamiento: {len(muestras)}')
    if muestras:
        dx = np.array([m[3] for m in muestras])
        dy = np.array([m[4] for m in muestras])
        print(f'  |dx| mediana {np.median(np.abs(dx)):.1f} max {np.abs(dx).max():.0f}')
        print('  hist |dx|: ' + ' '.join(
            f'{v}:{int((np.abs(dx) == v).sum())}' for v in range(0, 12)))
        print('  hist |dy|: ' + ' '.join(
            f'{v}:{int((np.abs(dy) == v).sum())}' for v in range(0, 12)))
        print()
        print('  primeros 60 desplazamientos:')
        print('   f     x     y    dx  dy')
        for m in muestras[:60]:
            print(f'{m[0]:6d} {m[1]:6.1f} {m[2]:6.1f} {m[3]:4d} {m[4]:4d}')

    with Path(r'K:\Documents\Proyecto predeterminado\romtools\muestras.csv').open(
            'w', encoding='utf-8') as fh:
        fh.write('frame,x,y,dx,dy\n')
        for m in muestras:
            fh.write(f'{m[0]},{m[1]:.1f},{m[2]:.1f},{m[3]},{m[4]}\n')


if __name__ == '__main__':
    main()
