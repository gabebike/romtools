"""
pelota2.py - Detectar la PELOTA en las capturas y cruzarla con WRAM.

Criterio: la pelota es un objeto PEQUEÑO (unos pocos pixels), que esta dentro
de la pista, y que se desplaza en LINEA RECTA de un frame al siguiente. Los
jugadores son grandes (area > 100) y no van recto.

Uso un predictor de velocidad constante para encadenar los blobs de un frame al
siguiente, de modo que un jugador que se agacha no rompe la pista.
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

# region de la pista en la captura (256x224). Ajuste amplio.
PISTA = (10, 245, 55, 205)      # xmin, xmax, ymin, ymax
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
        if len(p) != 1 + len(dirs):
            continue
        filas[int(p[0])] = [int(v) for v in p[1:]]
    return sorted(filas), dirs, filas


def blobs(img, previa):
    d = np.abs(img - previa).sum(axis=2)
    mask = d > 60
    lab, nlab = ndimage.label(mask)
    out = []
    for i in range(1, nlab + 1):
        ys, xs = np.where(lab == i)
        if not (1 <= len(xs) <= AREA_MAX):
            continue
        x, y = float(xs.mean()), float(ys.mean())
        if not (PISTA[0] <= x <= PISTA[1] and PISTA[2] <= y <= PISTA[3]):
            continue
        out.append((x, y, len(xs)))
    return out


def main():
    frames, dirs, mem = leer_mem()
    print(f'frames: {len(frames)} ({frames[0]}..{frames[-1]}), '
          f'direcciones: {len(dirs)}')

    # --- deteccion
    print()
    print('=== blobs pequenos dentro de la pista ===')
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
        b = blobs(img, previa)
        por_frame[fr] = b
        previa = img
    total = sum(len(v) for v in por_frame.values())
    print(f'frames con blobs: {len(por_frame)}, blobs totales: {total}')
    for fr in sorted(por_frame)[:10]:
        print(f'  f{fr}: ' + '  '.join(f'({x:.0f},{y:.0f})a{a}'
                                       for x, y, a in por_frame[fr]))

    # --- seguimiento con predictor de velocidad constante
    print()
    print('=== pistas (velocidad constante) ===')
    pistas = []
    for fr0 in sorted(por_frame):
        for (x0, y0, a0) in por_frame[fr0]:
            tr = [(fr0, x0, y0, a0)]
            vx = vy = None
            fr = fr0
            px, py = x0, y0
            while True:
                fr += 1
                if fr not in por_frame:
                    break
                ex = px + (vx or 0)
                ey = py + (vy or 0)
                mejor = None
                for (x, y, a) in por_frame[fr]:
                    dd = abs(x - ex) + abs(y - ey)
                    if dd <= DIST_MAX and (mejor is None or dd < mejor[0]):
                        mejor = (dd, x, y, a)
                if mejor is None:
                    break
                nvx, nvy = mejor[1] - px, mejor[2] - py
                vx = nvx if vx is None else vx * 0.4 + nvx * 0.6
                vy = nvy if vy is None else vy * 0.4 + nvy * 0.6
                px, py = mejor[1], mejor[2]
                tr.append((fr, px, py, mejor[3]))
                if len(tr) > 400:
                    break
            if len(tr) >= 12:
                pistas.append(tr)

    pistas.sort(key=lambda t: -len(t))
    print(f'pistas de >= 12 frames: {len(pistas)}')
    for t in pistas[:12]:
        xs = [p[1] for p in t]
        ys = [p[2] for p in t]
        print(f'  n={len(t):3d}  f{t[0][0]}-{t[-1][0]}  '
              f'X {min(xs):.0f}..{max(xs):.0f}  Y {min(ys):.0f}..{max(ys):.0f}  '
              + ' '.join(f'({p[1]:.0f},{p[2]:.0f})' for p in t[:10]))

    if not pistas:
        print('sin pistas; no se puede cruzar')
        return

    # --- cruce con WRAM usando la pista mas larga
    print()
    print('=== cruce con WRAM (pista mas larga) ===')
    mejor = pistas[0]
    print(f'pista usada: n={len(mejor)} f{mejor[0][0]}-{mejor[-1][0]}')
    pos = {p[0]: (p[1], p[2]) for p in mejor}

    res = []
    for j, d in enumerate(dirs):
        ok = 0
        tot = 0
        for i in range(len(mejor) - 1):
            fa = mejor[i][0]
            fb = mejor[i + 1][0]
            if fb != fa + 1:
                continue
            dx = round(pos[fb][0] - pos[fa][0])
            dy = round(pos[fb][1] - pos[fa][1])
            if dx == 0 and dy == 0:
                continue
            tot += 1
            dvv = mem[fb][j] - mem[fa][j]
            if dvv == dx or dvv == dy:
                ok += 1
        if tot and ok > tot * 0.5:
            res.append((ok / tot, ok, tot, d))
    res.sort(reverse=True)
    print(f'direcciones que siguen a la pelota: {len(res)}')
    print(f"{'dir':>7} {'acierto':>8} {'de':>5}")
    for frac, ok, tot, d in res[:15]:
        print(f'${d:05X} {frac*100:7.1f}% {ok:5d} {tot:5d}')

    out = ROMTOOLS / 'cruce.csv'
    cols = [d for _, _, _, d in res[:6]] or [0x0000]
    with out.open('w', encoding='utf-8') as fh:
        fh.write('frame,x,ypant,' + ','.join(f'${d:05X}' for d in cols) + '\n')
        idx = {d: dirs.index(d) for d in cols if d in dirs}
        for fr in frames:
            if fr in pos:
                x, y = pos[fr]
                vals = ','.join(str(mem[fr][idx[d]]) if d in idx else ''
                                for d in cols)
                fh.write(f'{fr},{x:.1f},{y:.1f},{vals}\n')
    print(f'\nCSV en {out}')


if __name__ == '__main__':
    main()
