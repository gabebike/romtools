"""
panoramica.py - LA CAMARA PANORAMICA, MEDIDA FRAME A FRAME.

EL ERROR QUE ME COMI
====================
Medi la camara con MEDIANAS sobre un muestreo. Las medianas dan el valor que
ocurre el 50% de las veces, o sea el caso "palo al centro", y el paneo se
escondia en los extremos. Concretamente, camara_mueve.py habia reportado:

    fondo lejano  mediana 48   min 26   max 50
    fondo cercano mediana 206  min 184  max 208

Los min (26 y 184) no eran ruido: eran el tope del paneo vertical. Y mi
conclusion de "la camara esta fija" salio de mirar solo las medianas.

ADEMAS MIS DEDOS MEDIANAS
==========================
    lateral izquierdo: mediana 21.0   rango 8-205
    lateral derecho  : mediana 234.0  rango 143-245
    centro           : recorrido 143.0 px      <-- el paneo, de verdad

Aqui se mide POR FRAME y sin promediar nada.

QUE SE MIDE
===========
En cada captura se localizan las cinco lineas horizontales de la pista y las
dos verticales (laterales). De ahi:
    - la fila superior e inferior de la pista: el desplazamiento VERTICAL
    - el centro de los laterales: el desplazamiento HORIZONTAL
    - la separacion de los laterales: si cambia, hay zoom; si no, paneo puro

Eso da el recorrido total del paneo y, al cruzarlo con la posicion de la
pelota (que ya se midio antes), el comportamiento.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DIR = Path(r'K:\Documents\Mesen2\LuaScriptData\captura')
AMBOS = Path(r'K:\Documents\Mesen2\LuaScriptData\ambos')


def lineas_horizontales(blanco, W, H):
    """Grupos de filas consecutivas con mucho blanco."""
    cuentas = blanco.sum(axis=1)
    grupos = []
    for y in range(H):
        if cuentas[y] > W * 0.45:
            if grupos and y - grupos[-1][1] <= 2:
                grupos[-1][1] = y
            else:
                grupos.append([y, y])
    return grupos


def medir(img):
    H, W = img.shape[:2]
    blanco = np.all(img >= 250, axis=2)
    g = lineas_horizontales(blanco, W, H)
    if len(g) < 3:
        return None
    filas = [(a + b) / 2 for a, b in g]
    y_sup, y_inf = filas[0], filas[-1]
    # la red es la linea de ancho completo; el fondo lejano es la primera
    # separacion lateral de la pista, medida en una banda baja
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
    return dict(
        y_sup=y_sup, y_inf=y_inf, alto=y_inf - y_sup,
        izq=float(np.median(izqs)), der=float(np.median(ders)),
        n_lineas=len(filas),
    )


def correr(carpeta, etiqueta):
    frames = sorted(int(p.stem[1:]) for p in carpeta.glob('f*.png')
                    if p.stem[1:].isdigit())
    if not frames:
        return None
    datos = []
    for fr in frames:
        img = np.asarray(Image.open(carpeta / f'f{fr}.png').convert('RGB'))
        m = medir(img)
        if m:
            m['fr'] = fr
            datos.append(m)
    print('=' * 76)
    print(etiqueta)
    print('=' * 76)
    print()
    print(f'  capturas con linea medida: {len(datos)} de {len(frames)}')
    if not datos:
        return None
    sup = np.array([d['y_sup'] for d in datos])
    inf = np.array([d['y_inf'] for d in datos])
    alto = np.array([d['alto'] for d in datos])
    izq = np.array([d['izq'] for d in datos])
    der = np.array([d['der'] for d in datos])
    cen = (izq + der) / 2
    sep = der - izq

    print()
    print(f'  {"":22}{"min":>8}{"mediana":>10}{"max":>8}{"recorrido":>12}')
    for nom, a in (('fondo lejano (y)', sup), ('fondo cercano (y)', inf),
                   ('alto de la pista', alto),
                   ('lateral izquierdo', izq), ('lateral derecho', der),
                   ('CENTRO (paneo x)', cen), ('separacion (zoom)', sep)):
        print(f'  {nom:22}{a.min():>8.0f}{np.median(a):>10.1f}{a.max():>8.0f}'
              f'{a.max() - a.min():>12.1f}')
    print()

    print('  EL PANEO VERTICAL (posicion de la pista respecto al centro):')
    print(f'    en el caso centrado la pista va de y={np.median(sup):.0f} '
          f'a y={np.median(inf):.0f}')
    print(f'    llega tan arriba como y={sup.min():.0f} y tan abajo como '
          f'y={inf.max():.0f}')
    print()
    print('  ¿PANE O ZOOM?')
    print(f'    recorrido del centro:   {cen.max() - cen.min():6.1f} px')
    print(f'    recorrido del alto:     {alto.max() - alto.min():6.1f} px')
    print(f'    recorrido de separacion:{sep.max() - sep.min():6.1f} px')
    if alto.max() - alto.min() <= 3 and sep.max() - sep.min() <= 3:
        print('    -> el alto y la separacion NO cambian: PANEO PURO.')
        print('       La escala de mi calibracion sigue valiendo.')
    else:
        print('    -> la escala cambia: hay zoom ademas de paneo.')
    print()

    print('  HISTOGRAMA DEL CENTRO (cuantas capturas en cada posicion):')
    vals, cuentas = np.unique(np.round(cen, 1), return_counts=True)
    top = sorted(zip(vals, cuentas), key=lambda t: -t[1])[:14]
    for v, c in sorted(top):
        print(f'    centro {v:7.1f}  x{c:4d}  {"#" * min(50, c // 6)}')
    print()

    print('  FRAMES DONDE HAY PANEO (centro fuera de 127.5 +- 1):')
    fuera = [d for d in datos if abs((d['izq'] + d['der']) / 2 - 127.5) > 1]
    print(f'    {len(fuera)} de {len(datos)} capturas')
    if fuera:
        frs = [d['fr'] for d in fuera]
        print(f'    rango de frames: f{min(frs)}..f{max(frs)}')
        # bloques contiguos
        bloques, ini = [], frs[0]
        for a, b in zip(frs, frs[1:]):
            if b - a > 12:
                bloques.append((ini, a))
                ini = b
        bloques.append((ini, frs[-1]))
        print(f'    {len(bloques)} episodios de paneo:')
        for a, b in bloques[:24]:
            sub = [d for d in fuera if a <= d['fr'] <= b]
            c = np.array([(d['izq'] + d['der']) / 2 for d in sub])
            s = np.array([d['y_sup'] for d in sub])
            print(f'      f{a}-f{b}  ({b - a + 1:4d} frames)  centro '
                  f'{c.min():.0f}..{c.max():.0f}  fondo lejano y '
                  f'{s.min():.0f}..{s.max():.0f}')
    print()
    return datos


def main():
    correr(AMBOS, '1. CARPETA "ambos" (261 frames consecutivos, f2600-f2860)')
    correr(DIR, '2. CARPETA "captura" (1801 frames consecutivos, f2600-f4400)')


if __name__ == '__main__':
    main()
