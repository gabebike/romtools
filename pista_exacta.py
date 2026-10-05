"""
pista_exacta.py - que lineas hay en la pista, y donde esta la pelota y los
personajes, en UNA captura del emulador a resolucion nativa (256x224).

Se imprime, para cada fila de la pista, las tiradas de blanco y de verde.
Con eso se ve que son las lineas horizontales (y si las de servicio estan
simetricas respecto de la red, como deben estar).

Ademas busca la pelota (el unico amarillo de la pista) y los personajes
(manchas de color sobre el fondo), y da sus cajas.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

FRAME = Path(r'K:\Documents\Mesen2\LuaScriptData\captura\f3500.png')


def tiradas(mask):
    """Tiradas contiguas True de la mascara. Devuelve [(ini, fin, largo)]."""
    xs = np.nonzero(mask)[0]
    if not len(xs):
        return []
    out = []
    ini = prev = xs[0]
    for x in xs[1:]:
        if x != prev + 1:
            out.append((ini, prev, prev - ini + 1))
            ini = x
        prev = x
    out.append((ini, prev, prev - ini + 1))
    return out


def main():
    img = np.asarray(Image.open(FRAME).convert('RGB'))
    H, W = img.shape[:2]
    r, g, b = img[:, :, 0].astype(int), img[:, :, 1].astype(int), img[:, :, 2].astype(int)

    print(f'captura: {FRAME.name}   {W}x{H}')
    print()

    blanco = (r >= 250) & (g >= 250) & (b >= 250)
    # verde de pista: el canal verde es el mayor y destaca de rojo y azul
    verde = (g >= r + 8) & (g >= b + 4) & (g > 45) & (g < 215)

    print('=== filas de la pista: tiradas de blanco y de verde ===')
    print('(solo las filas donde el blanco o el verde cambian de reparto)')
    print(f'{"y":>4} {"blanco":<34}{"verde":<34}')
    print(f'{"":>4} {"x0-x1 (largo)":<34}{"x0-x1 (largo)":<34}')
    prev_forma = None
    for y in range(40, 216):
        bl = [t for t in tiradas(blanco[y]) if t[2] >= 2]
        ve = [t for t in tiradas(verde[y]) if t[2] >= 3]
        forma = (tuple((t[0], t[1]) for t in bl), tuple((t[0], t[1]) for t in ve))
        if forma != prev_forma:
            bs = ' '.join(f'{a}-{b}({c})' for a, b, c in bl[:4])
            vs = ' '.join(f'{a}-{b}({c})' for a, b, c in ve[:4])
            print(f'{y:>4} {bs:<34}{vs:<34}')
            prev_forma = forma

    print()
    print('=== lineas horizontales: agrupadas ===')
    filas_bl = blanco.sum(axis=1)
    grupos = []
    for y in range(H):
        if filas_bl[y] > W * 0.40:
            if grupos and y - grupos[-1][1] <= 2:
                grupos[-1][1] = y
            else:
                grupos.append([y, y])
    y0s = [g[0] for g in grupos]
    y1s = [g[1] for g in grupos]
    print(f'  {len(grupos)} lineas: ' + ', '.join(f'y={a}' for a, _b in grupos))
    if grupos:
        alto = grupos[-1][0] - grupos[0][0]
        print(f'  de y={grupos[0][0]} a y={grupos[-1][0]}  ({alto} px de alto)')
        print('  posicion de cada linea (fraccion de la altura, desde arriba):')
        for i, (a, b) in enumerate(grupos):
            f = (a - grupos[0][0]) / alto
            t = tiradas(blanco[a:b + 1].any(axis=0))
            t = [x for x in t if x[2] >= 2]
            ancho = max((x[2] for x in t), default=0)
            x0 = t[0][0] if t else 0
            x1 = t[-1][1] if t else 0
            print(f'    {i}: y={a:3d}  frac {f:5.3f}  '
                  f'x {x0:3d}-{x1:3d} (ancho max {ancho:3d})')

    print()
    print('=== los laterales (columnas con mucho blanco) ===')
    cols_bl = blanco[grupos[0][0]:grupos[-1][0] + 1].sum(axis=0)
    for x in range(W):
        if cols_bl[x] > (grupos[-1][0] - grupos[0][0]) * 0.30:
            print(f'  x={x:3d}  blancos en {cols_bl[x]} filas')

    print()
    print('=== la pelota: el unico amarillo dentro de la pista ===')
    # amarillo: rojo y verde altos, azul bajo
    amarillo = (r > 150) & (g > 130) & (b < 110) & (r > b + 70) & (g > b + 60)
    ys, xs = np.nonzero(amarillo)
    # quedarse con la mancha mas grande cerca de la pista
    if len(xs):
        print(f'  {len(xs)} pixeles amarillos')
        # agrupar
        pts = list(zip(xs, ys))
        grupos_b = []
        while pts:
            sem = [pts.pop()]
            while sem:
                cx, cy = sem.pop()
                for j in range(len(pts) - 1, -1, -1):
                    px, py = pts[j]
                    if abs(px - cx) <= 3 and abs(py - cy) <= 3:
                        pts.pop(j)
                        sem.append((px, py))
            grupos_b.append(sem)
        grupos_b.sort(key=len, reverse=True)
        for gb in grupos_b[:4]:
            gx = [p[0] for p in gb]
            gy = [p[1] for p in gb]
            print(f'  mancha de {len(gb):3d} px: x {min(gx)}-{max(gx)}, '
                  f'y {min(gy)}-{max(gy)}  -> centro '
                  f'({(min(gx) + max(gx)) / 2:.1f}, {(min(gy) + max(gy)) / 2:.1f})'
                  f'  alto {max(gy) - min(gy) + 1} px, ancho {max(gx) - min(gx) + 1} px')
    else:
        print('  no hay pixeles amarillos en esta captura')

    print()
    print('=== los personajes: manchas de color que no son pista ni linea ===')
    # todo lo que no es verde de pista, no blanco, no esta en el fondo de la
    # pantalla, y esta dentro de la zona de juego
    otros = ~verde & ~blanco
    otros[:grupos[0][0] - 6, :] = False
    otros[grupos[-1][0] + 7:, :] = False
    otros[:, :6] = False
    otros[:, -6:] = False
    ys, xs = np.nonzero(otros)
    pts = set(zip(xs.tolist(), ys.tolist()))
    components = []
    while pts:
        sem = [pts.pop()]
        while sem:
            cx, cy = sem.pop()
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    p = (cx + dx, cy + dy)
                    if p in pts:
                        pts.discard(p)
                        sem.append(p)
        components.append(sem)
    components = [c for c in components if len(c) >= 12]
    components.sort(key=len, reverse=True)
    print(f'  {len(components)} manchas de 12 px o mas')
    for c in components[:8]:
        gx = [p[0] for p in c]
        gy = [p[1] for p in c]
        x0, x1, y0, y1 = min(gx), max(gx), min(gy), max(gy)
        an, al = x1 - x0 + 1, y1 - y0 + 1
        # colores dominantes de la mancha
        cols = {}
        for x, y in c:
            key = tuple(img[y, x] // 32)
            cols[key] = cols.get(key, 0) + 1
        top = sorted(cols.items(), key=lambda kv: -kv[1])[:3]
        txt = ' '.join(f'({k[0] * 32},{k[1] * 32},{k[2] * 32})x{v}'
                       for k, v in top)
        print(f'  {len(c):4d} px  x {x0:3d}-{x1:3d} (an {an:3d})  '
              f'y {y0:3d}-{y1:3d} (alto {al:3d})  rel {al / an:4.2f}  {txt}')


if __name__ == '__main__':
    main()
