"""
rebotes.py - Buscar la direccion de WRAM que reproduce los REBOTES de la
pelota vista en pantalla.

Por que esto y no correlacion: la correlacion da falsos positivos con rampas
monotonas lentas (como $1436/$143A, que suben +2/frame durante 25 frames y
"acompañan" a la pelota por casualidad). Lo que NO es casualidad es el cambio
de sentido: la pelota sube y baja, y en que frame exacto lo hace.

Procedimiento:
  1. de la pista de 90 frames extrae el signo de dy y de dx por frame,
  2. para cada direccion de WRAM calcula el signo de su delta por frame,
  3. puntua por coincidencia de signos Y por amplitud parecida.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DIR = Path(r'K:\Documents\Mesen2\LuaScriptData\ambos')
ROMTOOLS = Path(r'K:\Documents\Proyecto predeterminado\romtools')

PISTA = (10, 245, 55, 205)
AREA_MAX = 34
DIST_MAX = 22
MIN_RANGO = 12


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
            fr, px, py = fr0, x0, y0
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


def signo(vals):
    return np.array([0 if vals[i + 1] == vals[i]
                     else (1 if vals[i + 1] > vals[i] else -1)
                     for i in range(len(vals) - 1)])


def main():
    frames, dirs, mem = leer_mem()
    pistas = mejor_pista(frames)
    print(f'pistas: {len(pistas)}, mejor n={len(pistas[0])}')

    mejor = pistas[0]
    frs = [p[0] for p in mejor]
    sx = np.array([p[1] for p in mejor], dtype=float)
    sy = np.array([p[2] for p in mejor], dtype=float)
    sdx = signo(sx)
    sdy = signo(sy)

    print()
    print('=== la pelota en pantalla ===')
    print(f'  X {sx.min():.0f}..{sx.max():.0f}   Y {sy.min():.0f}..{sy.max():.0f}')
    print(f'  cambios de sentido en X: '
          f'{sum(1 for i in range(1, len(sdx)) if sdx[i] and sdx[i-1] and sdx[i] != sdx[i-1])}')
    print(f'  cambios de sentido en Y: '
          f'{sum(1 for i in range(1, len(sdy)) if sdy[i] and sdy[i-1] and sdy[i] != sdy[i-1])}')
    print('  Y por frame: ' + ' '.join(f'{v:.0f}' for v in sy))

    print()
    print('=== direcciones que reproducen los cambios de sentido ===')
    print(f"{'dir':>7} {'aciertoX':>9} {'aciertoY':>9} {'rango':>12} "
          f"{'revY':>5}  serie Y")
    res = []
    for j, d in enumerate(dirs):
        v = [mem[f][j] for f in frs]
        if max(v) - min(v) < MIN_RANGO:
            continue
        dv = signo(v)
        okx = sum(1 for i in range(len(dv)) if sdx[i] == dv[i])
        oky = sum(1 for i in range(len(dv)) if sdy[i] == dv[i])
        rx = okx / len(dv)
        ry = oky / len(dv)
        rev = sum(1 for i in range(1, len(dv))
                  if dv[i] and dv[i - 1] and dv[i] != dv[i - 1])
        res.append((max(rx, ry), rx, ry, rev, d, v, min(v), max(v)))

    res.sort(reverse=True)
    for score, rx, ry, rev, d, v, lo, hi in res[:20]:
        print(f'${d:05X} {rx*100:8.1f}% {ry*100:8.1f}% {lo:5d}..{hi:<5d} {rev:5d}  ' +
              ' '.join(f'{x}' for x in v[:40]))


if __name__ == '__main__':
    main()
