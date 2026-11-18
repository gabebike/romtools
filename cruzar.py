"""
cruzar.py - Correlacionar la trayectoria de la pelota con las 802 direcciones.

por que correlacion y no igualdad: la posicion en pantalla es la PROYECCION
de la posicion en el mundo. Si el juego guarda el mundo en 16 bits de punto
fijo (8.8) o en unidades propias, el valor crudo no coincide con los pixeles,
pero es una transformacion AFIN (escala + desplazamiento). El coeficiente de
Pearson es invariante a ambas, asi que la correlacion maxima identifica el
campo aunque no sepamos la escala.

pearson(r) alto  ->  esa direccion es la coordenada X (o Y) de la pelota.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DIR = Path(r'R:\Documents\Mesen2\LuaScriptData\ambos')
ROMTOOLS = Path(r'R:\Documents\Proyecto predeterminado\romtools')

PISTA = (10, 245, 55, 205)
AREA_MAX = 34
DIST_MAX = 22


def leer_mem():
    dirs_txt = (ROMTOOLS / 'dirs_lua.txt').read_text(encoding='utf-8')
    dirs = [int(x, 16) for x in re.findall(r'0x([0-9A-F]{5})', dirs_txt)]
    filas = {}
    for ln in (DIR / 'mem.txt').read_text(errors='replace').splitlines():
        if ln.startswith('#') or not ln.strip():
            continue
        p = ln.split()
        if len(p) == 1 + len(dirs):
            filas[int(p[0])] = [int(v) for v in p[1:]]
    return sorted(filas), dirs, filas


def blobs(img, previa):
    d = np.abs(img - previa).sum(axis=2)
    lab, nlab = ndimage.label(d > 60)
    out = []
    for i in range(1, nlab + 1):
        ys, xs = np.where(lab == i)
        if not (1 <= len(xs) <= AREA_MAX):
            continue
        x, y = float(xs.mean()), float(ys.mean())
        if PISTA[0] <= x <= PISTA[1] and PISTA[2] <= y <= PISTA[3]:
            out.append((x, y, len(xs)))
    return out


def mejor_pista(frames):
    por_frame = {}
    previa = None
    for fr in frames:
        p = DIR / f'f{fr}.png'
        if not p.exists():
            continue
        img = np.asarray(Image.open(p).convert('RGB'), dtype=np.int16)
        if previa is None:
            previa = img
            continue
        por_frame[fr] = blobs(img, previa)
        previa = img

    pistas = []
    for fr0 in sorted(por_frame):
        for (x0, y0, _a) in por_frame[fr0]:
            tr = [(fr0, x0, y0)]
            vx = vy = None
            fr = fr0
            px, py = x0, y0
            while True:
                fr += 1
                if fr not in por_frame:
                    break
                ex, ey = px + (vx or 0), py + (vy or 0)
                mejor = None
                for (x, y, _a) in por_frame[fr]:
                    dd = abs(x - ex) + abs(y - ey)
                    if dd <= DIST_MAX and (mejor is None or dd < mejor[0]):
                        mejor = (dd, x, y)
                if mejor is None:
                    break
                nvx, nvy = mejor[1] - px, mejor[2] - py
                vx = nvx if vx is None else vx * 0.4 + nvx * 0.6
                vy = nvy if vy is None else vy * 0.4 + nvy * 0.6
                px, py = mejor[1], mejor[2]
                tr.append((fr, px, py))
                if len(tr) > 400:
                    break
            if len(tr) >= 30:
                pistas.append(tr)
    pistas.sort(key=lambda t: -len(t))
    return pistas


def main():
    frames, dirs, mem = leer_mem()
    print(f'frames: {len(frames)}, direcciones: {len(dirs)}')

    pistas = mejor_pista(frames)
    print(f'pistas >= 30 frames: {len(pistas)}')
    for t in pistas[:6]:
        xs = [p[1] for p in t]
        ys = [p[2] for p in t]
        print(f'  n={len(t):3d} f{t[0][0]}-{t[-1][0]} '
              f'X {min(xs):.0f}..{max(xs):.0f} Y {min(ys):.0f}..{max(ys):.0f}')

    print()
    print('=== correlacion con la pelota ===')
    print(f"{'dir':>7} {'r con X':>9} {'r con Y':>9}  serie (muestra)")
    resultados = []
    for pista in pistas[:6]:
        frs = [p[0] for p in pista]
        if len(frs) < 30:
            continue
        sx = np.array([p[1] for p in pista], dtype=float)
        sy = np.array([p[2] for p in pista], dtype=float)
        for j, d in enumerate(dirs):
            v = np.array([mem[f][j] for f in frs], dtype=float)
            if v.std() == 0:
                continue
            rx = abs(np.corrcoef(v, sx)[0, 1])
            ry = abs(np.corrcoef(v, sy)[0, 1])
            if max(rx, ry) > 0.80:
                resultados.append((max(rx, ry), rx, ry, d,
                                   [mem[f][j] for f in frs], pista))
    resultados.sort(reverse=True, key=lambda r: r[0])
    vistos = set()
    n = 0
    for r, rx, ry, d, serie, pista in resultados:
        if d in vistos:
            continue
        vistos.add(d)
        n += 1
        print(f'${d:05X} {rx:9.4f} {ry:9.4f}  ' +
              ' '.join(f'{v}' for v in serie[:24]))
        if n >= 25:
            break

    if not resultados:
        print('  ninguna direccion con correlacion > 0.80')
        return

    # CSV con las 4 mejores
    out = ROMTOOLS / 'correlacion.csv'
    top = []
    vistos2 = set()
    for r, rx, ry, d, serie, pista in resultados:
        if d in vistos2:
            continue
        vistos2.add(d)
        top.append((d, serie, rx, ry, pista))
        if len(top) >= 4:
            break
    with out.open('w', encoding='utf-8') as fh:
        fh.write('frame,pant_x,pant_y,' +
                 ','.join(f'${d:05X}' for d, *_ in top) + '\n')
        for i in range(len(top[0][1])):
            fh.write(f'{top[0][4][i][0]},{top[0][4][i][1]:.1f},'
                     f'{top[0][4][i][2]:.1f},' +
                     ','.join(str(t[1][i]) for t in top) + '\n')
    print(f'\nCSV en {out}')


if __name__ == '__main__':
    main()
