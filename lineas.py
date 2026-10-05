"""
lineas.py - Geometria de la pista del ORIGINAL, fila a fila.

Las lineas son blanco puro (255,255,255). Se promedian varios frames para
borrar los sprites (jugadores, arbitro) y que solo queden las lineas.

De aqui sale la CALIBRACION de la camara: como el ancho de la pista en
metros es fijo (10.97 m en dobles), los pixeles por metro de cada fila son
ancho_px / 10.97. Eso es lo que permite pasar de "2..15 px/frame" a m/s.

Salida: geom_pista.csv  frame,y,runs_de_blanco
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DIR = Path(r'K:\Documents\Mesen2\LuaScriptData\captura')

ANCHO_DOBLES_M = 10.970


def blancos(img):
    return np.all(img >= 250, axis=2)


def runs(fila):
    """Runs de True en una fila booleana."""
    out = []
    x = 0
    n = len(fila)
    while x < n:
        if fila[x]:
            ini = x
            while x < n and fila[x]:
                x += 1
            out.append((ini, x - 1))
        else:
            x += 1
    return out


def main():
    frames = sorted(int(p.stem[1:]) for p in DIR.glob('f*.png')
                    if p.stem[1:].isdigit())
    # una ventana de 40 frames del fondo de pista, saltando los instantes
    # en los que hay un jugador en la linea de fondo
    mitad = frames[len(frames) // 2]
    sel = [f for f in frames if mitad - 20 <= f <= mitad + 20]
    print(f'muestras: {sel[0]}..{sel[-1]} ({len(sel)} frames)')

    acc = np.zeros((224, 256), dtype=np.int32)
    for fr in sel:
        acc += blancos(np.asarray(Image.open(DIR / f'f{fr}.png')
                                  .convert('RGB'))).astype(np.int32)
    # una linea es "de verdad" si aparece en >= 80% de los frames
    frac = acc / len(sel)

    print()
    print('=== runs de blanco por fila (>=80% de los frames) ===')
    print('   y   runs (x0-x1)                                ancho  px/m')
    filas = []
    for y in range(224):
        r = [t for t in runs(frac[y] >= 0.8) if t[1] - t[0] >= 0]
        if not r:
            continue
        filas.append((y, r))
        if y % 2 == 0:
            x0 = min(a for a, _ in r)
            x1 = max(b for _, b in r)
            ancho = x1 - x0 + 1
            desc = ' '.join(f'{a}-{b}' for a, b in r[:8])
            print(f'{y:4d}  {desc:42s} {ancho:5d} '
                  f'{ancho / ANCHO_DOBLES_M:6.2f}')

    # ---- verticales: seguir cada linea a lo largo de las filas
    print()
    print('=== lineas verticales (columnas que son blanco en muchas filas) ===')
    colcount = (frac >= 0.8).sum(axis=0)
    candidatas = [x for x in range(256) if colcount[x] >= 30]
    # agrupar contiguas
    grupos = []
    for x in candidatas:
        if grupos and x - grupos[-1][-1] <= 1:
            grupos[-1].append(x)
        else:
            grupos.append([x])
    for g in grupos:
        centro = sum(g) / len(g)
        filas_ok = np.where(frac[:, g[0]] >= 0.8)[0]
        print(f'  x={g[0]}-{g[-1]} (centro {centro:6.1f}) presente en '
              f'{len(filas_ok):3d} filas, y={filas_ok[0]}..{filas_ok[-1]}')

    # ---- guardar
    with (Path(r'K:\Documents\Proyecto predeterminado\romtools')
          / 'geom_pista.csv').open('w', encoding='utf-8') as fh:
        fh.write('y,runs\n')
        for y, r in filas:
            fh.write(f'{y},"' + ' '.join(f'{a}-{b}' for a, b in r) + '"\n')
    print('\nCSV en romtools/geom_pista.csv')


if __name__ == '__main__':
    main()