"""
panoramica2.py - CUANTO SE MUEVE LA CAMARA Y QUE LA MUEVE.

LO QUE YA ESTA MEDIDO
=====================
En la carpeta "ambos" (261 frames consecutivos, sin frames fallidos):

    alto de la pista      158 px   recorrido 0.0     <- NO HAY ZOOM
    fondo lejano         y=48     llega a y=22        <- paneo vertical 28 px
    fondo cercano        y=206    llega a y=180
    centro lateral       x=127,5  llega a x=118       <- paneo lateral ~10 px
    235 de 261 frames con el centro en 127,5 (el 90%)

O sea: paneo puro, sin zoom. La escala de mi calibracion (158 px de alto) sigue
valiendo; lo que se mueve es el origen.

LO QUE FALTA
============
Que la mueve SEGUN DONDE VA LA PELOTA, que es lo que dice el usuario. Eso se
comprueba cruzando el desplazamiento de la camara con la posicion de la pelota
en el MISMO frame.

METODO
======
1. Se mide la pista (fila superior e inferior, centro de los laterales).
2. Se localiza la pelota: el blob amarillo, que es lo unico de ese color
   dentro de la pista (romtools/pelota9.py ya lo hace bien).
3. Se calcula el desplazamiento respecto al caso centrado (x=127.5, y=48).
4. Se cruza: desplazamiento de camara frente a posicion de la pelota.

CUIDADO CON LOS FRAMES FALLIDOS
===============================
En la carpeta "captura" hay frames en los que la separacion de los laterales se
sale del rango normal (37 px, 228 px...). Eso es un jugador tapando un lateral
o la pelota, no la camara. Se descartan por rango.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

AMBOS = Path(r'K:\Documents\Mesen2\LuaScriptData\ambos')
CAPTURA = Path(r'K:\Documents\Mesen2\LuaScriptData\captura')

# caso centrado, medido
X_CENTRO = 127.5
Y_FAR_CENTRADO = 48.0
SEP_MIN, SEP_MAX = 205, 232          # rango legitimo de separacion
ALTO_MIN, ALTO_MAX = 154, 162        # el alto no cambia: 158 +-2


def medir(img):
    H, W = img.shape[:2]
    r = img[:, :, 0].astype(int)
    g = img[:, :, 1].astype(int)
    b = img[:, :, 2].astype(int)
    blanco = np.all(img >= 250, axis=2)

    filas = [y for y in range(H) if blanco[y].sum() > W * 0.45]
    if len(filas) < 3:
        return None
    grupos = []
    for y in filas:
        if grupos and y - grupos[-1][1] <= 2:
            grupos[-1][1] = y
        else:
            grupos.append([y, y])
    sup = grupos[0][0]
    inf = grupos[-1][0]
    alto = inf - sup
    if not (ALTO_MIN <= alto <= ALTO_MAX):
        return None

    banda = range(int(H * 0.55), int(H * 0.85), 3)
    izqs, ders = [], []
    for y in banda:
        xs = np.nonzero(blanco[y])[0]
        xs = xs[(xs > 4) & (xs < W - 5)]
        if len(xs) >= 2:
            izqs.append(int(xs.min()))
            ders.append(int(xs.max()))
    if len(izqs) < 4:
        return None
    izq, der = float(np.median(izqs)), float(np.median(ders))
    sep = der - izq + 1
    if not (SEP_MIN <= sep <= SEP_MAX):
        return None

    # la pelota: blob amarillo dentro de la pista
    m = (b < 70) & (g > 150) & (r > 150)
    lab, n = ndimage.label(m)
    bx = by = None
    if n:
        mejor = None
        for i, sl in enumerate(ndimage.find_objects(lab), start=1):
            ys, xs = sl
            if xs.stop - xs.start > 7 or ys.stop - ys.start > 7:
                continue
            sub = lab[sl] == i
            k = int(sub.sum())
            if not (3 <= k <= 20):
                continue
            yy, xx = np.nonzero(sub)
            cx, cy = float(xx.mean() + xs.start), float(yy.mean() + ys.start)
            if mejor is None or k > mejor[0]:
                mejor = (k, cx, cy)
        if mejor:
            bx, by = mejor[1], mejor[2]

    return dict(sup=sup, inf=inf, alto=alto, izq=izq, der=der, sep=sep,
                cen=(izq + der) / 2, bx=bx, by=by)


def correr(carpeta, etiqueta, limite=None):
    frames = sorted(int(p.stem[1:]) for p in carpeta.glob('f*.png')
                    if p.stem[1:].isdigit())
    if limite:
        frames = frames[:limite]
    print('=' * 78)
    print(etiqueta)
    print('=' * 78)
    print(f'  frames en la carpeta: {len(frames)}  f{frames[0]}..f{frames[-1]}')
    print()

    filas = []
    for fr in frames:
        img = np.asarray(Image.open(carpeta / f'f{fr}.png').convert('RGB'))
        m = medir(img)
        if m:
            m['fr'] = fr
            filas.append(m)

    print(f'  frames con medicion limpia: {len(filas)} de {len(frames)}')
    if len(filas) < 10:
        print('  muy pocos, no es concluyente')
        return None
    print()

    dx = np.array([d['cen'] - X_CENTRO for d in filas])
    dy = np.array([d['sup'] - Y_FAR_CENTRADO for d in filas])

    print('  EL DESPLAZAMIENTO DE LA CAMARA')
    print()
    print(f'  {"":16}{"min":>8}{"mediana":>10}{"max":>10}{"recorrido":>11}')
    print(f'  {"x (lateral)":16}{dx.min():>8.1f}{np.median(dx):>10.1f}'
          f'{dx.max():>10.1f}{dx.max() - dx.min():>11.1f}')
    print(f'  {"y (vertical)":16}{dy.min():>8.1f}{np.median(dy):>10.1f}'
          f'{dy.max():>10.1f}{dy.max() - dy.min():>11.1f}')
    print()
    print(f'  el alto de la pista no cambia: '
          f'{min(d["alto"] for d in filas)}..{max(d["alto"] for d in filas)} px')
    print(f'  la separacion de los laterales: '
          f'{min(d["sep"] for d in filas)}..{max(d["sep"] for d in filas)} px')
    print()
    print('  -> paneo puro. La calibracion de la ESCALA sigue valiendo.')
    print()

    pan = [d for d in filas if abs(d['cen'] - X_CENTRO) > 1
           or abs(d['sup'] - Y_FAR_CENTRADO) > 1]
    print(f'  frames con la camara desplazada: {len(pan)} de {len(filas)} '
          f'({100 * len(pan) / len(filas):.1f}%)')
    print()

    # ---- la relacion con la pelota
    print('  LA PELOTA EN LOS FRAMES CON LA CAMARA DESPLAZADA')
    print()
    conbola = [d for d in pan if d['bx'] is not None]
    print(f'  de esos, {len(conbola)} tienen la pelota visible')
    if conbola:
        print()
        print(f'  {"dx cam":>8}{"dy cam":>8}{"pelota x":>10}{"pelota y":>10}'
              f'{"dist al centro":>15}')
        for d in conbola[:22]:
            print(f'  {d["cen"] - X_CENTRO:>8.1f}{d["sup"] - Y_FAR_CENTRADO:>8.1f}'
                  f'{d["bx"]:>10.1f}{d["by"]:>10.1f}'
                  f'{d["bx"] - X_CENTRO:>15.1f}')
        # correlacion
        dxc = np.array([d['cen'] - X_CENTRO for d in conbola])
        dyc = np.array([d['sup'] - Y_FAR_CENTRADO for d in conbola])
        bxs = np.array([d['bx'] - X_CENTRO for d in conbola])
        bys = np.array([d['by'] for d in conbola])
        print()
        for nom, cam, pel in (('lateral', dxc, bxs),
                              ('vertical', dyc, bys)):
            if pel.std() > 0.01 and cam.std() > 0.01:
                r = float(np.corrcoef(cam, pel)[0, 1])
                print(f'  correlacion {nom}: camara vs pelota = {r:+.3f}')
            else:
                print(f'  correlacion {nom}: no se puede (una de las dos '
                      f'series es constante)')
    print()

    # todos los frames, para tener la correlacion completa
    todos = [d for d in filas if d['bx'] is not None]
    if len(todos) > 20:
        print('  CORRELACION SOBRE TODOS LOS FRAMES CON PELOTA')
        print()
        dxc = np.array([d['cen'] - X_CENTRO for d in todos])
        dyc = np.array([d['sup'] - Y_FAR_CENTRADO for d in todos])
        bxs = np.array([d['bx'] - X_CENTRO for d in todos])
        bys = np.array([d['by'] for d in todos])
        for nom, cam, pel in (('lateral', dxc, bxs), ('vertical', dyc, bys)):
            if pel.std() > 0.01 and cam.std() > 0.01:
                r = float(np.corrcoef(cam, pel)[0, 1])
                print(f'  {nom:10} camara vs pelota: r = {r:+.3f}  '
                      f'(n={len(todos)})')
        print()
        print('  Una correlacion alta y positiva significa que la camara va')
        print('  en el MISMO sentido que la pelota, que es "se mueve segun')
        print('  donde vaya la pelota".')
    print()
    return filas


def main():
    correr(AMBOS, '1. "ambos" (261 frames consecutivos)')
    correr(CAPTURA, '2. "captura" (1801 frames consecutivos)')


if __name__ == '__main__':
    main()
