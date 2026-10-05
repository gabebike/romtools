"""
todas.py - PROBAR TODAS LAS COLUMNAS DEL PPU CONTRA LA POSICION DE LA PISTA.

POR QUE
=======
Ya se han descartado, con numeros y no con intuicion:

    centerX / centerY (M7X, M7Y)   clavados en 128 y 56 durante 7200 frames
    matrix[0..3] (M7A..M7D)         la identidad: 256, 0, 0, 256
    layers[0].vscroll               R2 = 0.11
    layers[0].hscroll               R2 = 0.03

La capa de Mode 7 no se mueve, y sin embargo la pista en pantalla se desplaza
hasta 28 px. Este script prueba las 44 claves del PPU que pueden tener algo que
ver con una traslacion (scroll, window, mask, offset, matrix, center, layer,
bgmode, tilemap), todas contra la posicion medida de la pista en la captura DEL
MISMO FRAME. Sin suponer cual es la buena: se calculan todas y se mira.

EL FILTRO ES ESTE
=================
Una columna solo vale si:

    R2 > 0.90   Y   el rmse en pixeles por debajo de 2

El segundo requisito es el que importa. Con 44 columnas y 2400 frames, alguna
va a salir con R2 alto por casualidad. Pero que además el error sea de menos de
2 px es otra cosa: significa que la relacion predice la posicion de la pista
frame a frame. Eso ya no lo puede dar el azar.

Y hay una comprobacion mas fuerte, la de VERIFICACION: se ajusta con la mitad
de los frames y se prueba con la otra mitad, que no se ha usado. Si aguanta
ahi, la columna es de verdad la camara.

QUE PASA SI NADA LLEGA AL FILTRO
================================
Entonces la conclusion es que NO HAY CAMARA que leer en el PPU: la pista se
dibuja reescribiendo el mosaico, no desplazando un scroll. En ese caso el
"paneo" que medi en las capturas es real, pero no es un registro de camara, y
la ley no se puede copiar del estado del PPU: habria que mirar WRAM o los
mosaicos. Es una respuesta negativa, pero es una respuesta.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

BASE = Path(r'K:\Documents\Mesen2\LuaScriptData\m7probe')
REF_Y = 47.0
R2_MIN = 0.90
RMSE_MAX = 2.0


def medir_pan(img):
    H, W = img.shape[:2]
    m = img.min(axis=2) >= 120
    filas = [y for y in range(H) if m[y].sum() > W * 0.45]
    if len(filas) < 3:
        return None
    g = []
    for y in filas:
        if g and y - g[-1][1] <= 2:
            g[-1][1] = y
        else:
            g.append([y, y])
    # el fondo lejano es el grupo mas alto. En el modo con banda de red de 15 px
    # hay que saltar ese grupo, que es el mas grueso
    if g and (g[-1][1] - g[-1][0]) > 8:
        g = g[:-1]
    if len(g) < 2:
        return None
    return float(g[0][0] - REF_Y)


def main():
    txt = BASE / 'm7todo.txt'
    if not txt.exists():
        print('falta m7todo.txt')
        return
    lineas = txt.read_text(encoding='utf-8', errors='replace').splitlines()

    i_frame = next((i for i, l in enumerate(lineas) if l.strip() == 'frame'), None)
    if i_frame is None:
        print('no hay cabecera')
        return
    claves = []
    j = i_frame + 1
    while j < len(lineas) and lineas[j].strip() and not lineas[j].startswith('==='):
        claves.append(lineas[j].strip())
        j += 1
    while j < len(lineas) and not lineas[j].startswith('==='):
        j += 1

    filas = []
    for l in lineas[j:]:
        if not l or l.startswith('==='):
            continue
        p = l.split('\t')
        if len(p) == len(claves) + 1:
            filas.append(p)
    print(f'columnas: {len(claves)}   filas: {len(filas)}')
    print()

    print('midiendo la pista, una captura por frame...')
    pngs = {}
    for p in BASE.glob('t*.png'):
        if p.stem[1:].isdigit():
            pngs[int(p.stem[1:])] = p
    print(f'capturas: {len(pngs)}')

    datos = []
    sinp = 0
    for f in filas:
        p = pngs.get(int(f[0]))
        if p is None:
            continue
        img = np.asarray(Image.open(p).convert('RGB'))
        pan = medir_pan(img)
        if pan is None:
            sinp += 1
            continue
        datos.append((f, pan))
    print(f'frames con pista: {len(datos)}   sin pista: {sinp}')
    print()

    if len(datos) < 200:
        print('pocos frames')
        return

    pan = np.array([d[1] for d in datos])
    print('=' * 78)
    print('1. EL RANGO DE LA PISTA EN ESTE TROZO')
    print('=' * 78)
    print()
    print(f'  paneo de la pista: {pan.min():+.0f} .. {pan.max():+.0f} px'
          f'   mediana {np.median(pan):+.0f}   '
          f'{len(set(pan.tolist()))} valores distintos')
    print(f'  frames en cero: {(pan == 0).mean() * 100:.1f}%')
    print()

    print('=' * 78)
    print(f'2. LAS {len(claves)} COLUMNAS CONTRA EL PANEO, ORDENADAS POR R2')
    print('=' * 78)
    print()
    print(f'  {"columna":40}{"a":>11}{"R2":>9}{"rmse px":>10}')
    print('  ' + '-' * 70)
    res = []
    for ci, k in enumerate(claves):
        col = []
        ok = True
        for f in datos:
            v = f[0][ci + 1]
            try:
                col.append(float(v))
            except ValueError:
                ok = False
                break
        if not ok:
            continue
        a = np.array(col)
        if a.std() < 1e-9 or pan.std() < 1e-9:
            continue
        A = np.vstack([a, np.ones(len(a))]).T
        (c, d), *_ = np.linalg.lstsq(A, pan, rcond=None)
        pred = c * a + d
        rmse = float(np.sqrt(np.mean((pred - pan) ** 2)))
        ss = float(np.sum((pan - pan.mean()) ** 2))
        r2 = 1 - float(np.sum((pred - pan) ** 2)) / ss
        res.append((r2, rmse, k, c, d, a))

    res.sort(reverse=True)
    for r2, rmse, k, c, d, a in res[:14]:
        marca = ''
        if r2 > R2_MIN and rmse < RMSE_MAX:
            marca = '   <<< PASA EL FILTRO'
        print(f'  {k:40}{c:>11.4f}{r2:>9.4f}{rmse:>10.3f}{marca}')
    print()

    pasan = [r for r in res if r[0] > R2_MIN and r[1] < RMSE_MAX]
    print('=' * 78)
    print('3. VEREDICTO')
    print('=' * 78)
    print()
    if not pasan:
        print(f'  NINGUNA de las {len(res)} columnas pasa el filtro')
        print(f'  (R2 > {R2_MIN} y rmse < {RMSE_MAX} px).')
        print()
        print('  La mejor se queda en R2 = %.4f con %.2f px de error.' % res[0][:2])
        print()
        print('  CONCLUSION NEGATIVA, pero es una conclusion:')
        print('  la pista NO se dibuja desplazando un scroll del PPU, ni el')
        print('  centro de Mode 7, ni la matriz. Se dibuja reescribiendo el')
        print('  mosaico de fondo, o con sprites. No hay una "camara" que leer.')
        print()
        print('  Lo que queda por hacer seria mirar los mosaicos o la WRAM, que')
        print('  es mas de lo que cabe aqui.')
    else:
        r2, rmse, k, c, d, a = pasan[0]
        print(f'  {len(pasan)} columnas pasan el filtro. La mejor: {k}')
        print()
        print(f'    pan = {c:.4f} * {k} + {d:.2f}')
        print(f'    R2 = {r2:.5f}   rmse = {rmse:.3f} px')
        print()
        mitad = len(pan) // 2
        A1 = np.vstack([a[:mitad], np.ones(mitad)]).T
        (c1, d1), *_ = np.linalg.lstsq(A1, pan[:mitad], rcond=None)
        pred2 = c1 * a[mitad:] + d1
        rmse2 = float(np.sqrt(np.mean((pred2 - pan[mitad:]) ** 2)))
        print(f'    VERIFICACION fuera de muestra (ajustada con {mitad} frames,')
        print(f'    probada con los {len(pan) - mitad} restantes):')
        print(f'      a = {c1:.4f}   b = {d1:.2f}   rmse = {rmse2:.3f} px')
        if rmse2 < RMSE_MAX:
            print()
            print('      -> SE SOSTIENE. Esta es la camara, leida del juego.')
        else:
            print()
            print(f'      -> no se sostiene fuera de muestra ({rmse2:.2f} px).')
            print('         Coincide en la muestra por casualidad de los datos.')


if __name__ == '__main__':
    main()