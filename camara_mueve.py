"""
camara_mueve.py - ¿La camara del original es una proyeccion FIJA?

Salio de mirar un longplay de youtube (t=120): ahi la pista se ve con un
aspecto de 1.88 y solo un 4% de estrechamiento entre las dos lineas de fondo.
La captura del emulador (f3500.png) da 1.39 y un 14%. O sea que O SON DOS
VISTAS DISTINTAS, o la camara se mueve durante el partido.

La segunda lectura importa mucho: si la camara se mueve, la proyeccion que se
calibro en camara_orig.py solo vale para una vista, y el clon tendria que
reproducir el movimiento.

Metodo: en cada captura se localizan las lineas horizontales-blancas largas
(lineas de fondo y red) y las verticales (laterales). Con 1802 capturas se
mira si esas posiciones varian de una a otra.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DIR = Path(r'K:\Documents\Mesen2\LuaScriptData\captura')


def geometria(img):
    """Devuelve las filas-blancas-largas y las columnas-blancas-largas."""
    W, H = img.shape[1], img.shape[0]
    blanco = np.all(img >= 250, axis=2)
    filas = blanco.sum(axis=1)
    cols = blanco.sum(axis=0)
    return filas, cols, blanco


def main():
    frames = sorted(int(p.stem[1:]) for p in DIR.glob('f*.png')
                    if p.stem[1:].isdigit())
    print(f'capturas: {len(frames)}  f{frames[0]}..f{frames[-1]}')
    paso = max(1, len(frames) // 120)
    sel = frames[::paso][:120]
    print(f'muestreadas: {len(sel)}')

    datos = []
    for fr in sel:
        img = np.asarray(Image.open(DIR / f'f{fr}.png').convert('RGB'))
        W, H = img.shape[1], img.shape[0]
        blanco = np.all(img >= 250, axis=2)
        filas = blanco.sum(axis=1)
        # filas con mucho blanco = lineas de fondo
        cand = [y for y in range(H) if filas[y] > W * 0.45]
        grupos = []
        for y in cand:
            if grupos and y - grupos[-1][1] <= 2:
                grupos[-1][1] = y
            else:
                grupos.append([y, y])
        if len(grupos) < 2:
            continue
        arriba = grupos[0][0]
        abajo = grupos[-1][0]
        # ancho de la pista en esas dos filas: primer y ultimo blanco
        def extremos(y):
            xs = np.nonzero(blanco[y])[0]
            return (int(xs.min()), int(xs.max())) if len(xs) else (0, 0)
        a0, a1 = extremos(arriba)
        b0, b1 = extremos(abajo)
        datos.append(dict(fr=fr, arriba=arriba, abajo=abajo,
                          alto=abajo - arriba,
                          ancho_arriba=a1 - a0 + 1, ancho_abajo=b1 - b0 + 1,
                          lineas=[(g[0], g[1]) for g in grupos]))

    if not datos:
        print('no se detectaron dos lineas de fondo en ninguna captura')
        return

    arr = np.array([d['arriba'] for d in datos])
    aba = np.array([d['abajo'] for d in datos])
    alto = np.array([d['alto'] for d in datos])
    wa = np.array([d['ancho_arriba'] for d in datos])
    wb = np.array([d['ancho_abajo'] for d in datos])

    print()
    print('=== la pista en la pantalla del emulador (256x224) ===')
    print(f'  fondo lejano : mediana {int(np.median(arr))}  '
          f'rango {arr.min()}-{arr.max()}')
    print(f'  fondo cercano: mediana {int(np.median(aba))}  '
          f'rango {aba.min()}-{aba.max()}')
    print(f'  ALTURA       : mediana {int(np.median(alto))} px  '
          f'rango {alto.min()}-{alto.max()}')
    print(f'  ancho en la fila del fondo lejano   : mediana '
          f'{int(np.median(wa))} px  rango {wa.min()}-{wa.max()}')
    print(f'  ancho en la fila del fondo cercano  : mediana '
          f'{int(np.median(wb))} px  rango {wb.min()}-{wb.max()}')
    print(f'  estrechamiento (ancho_arriba/ancho_abajo): '
          f'{np.median(wa) / np.median(wb):.3f}')
    print(f'  aspecto ancho/alto: {np.median(wb) / np.median(alto):.3f}')

    print()
    print('=== cuantas lineas horizontales se ven y donde ===')
    from collections import Counter
    n = Counter(len(d['lineas']) for d in datos)
    print(f'  numero de lineas por captura: {dict(sorted(n.items()))}')
    # posicion relativa de cada linea, en fraccion de la altura de la pista
    rel = Counter()
    for d in datos:
        for (y0, y1) in d['lineas']:
            rel[round(((y0 + y1) / 2 - d['arriba']) / d['alto'], 2)] += 1
    print('  posicion de cada linea (fraccion desde el fondo lejano):')
    for k, v in sorted(rel.items()):
        print(f'    {k:5.2f}  {"#" * min(50, v)} {v}')

    print()
    print('=== COMPARACION CON EL LONGPLAY DE YOUTUBE (t=120) ===')
    print(f'  el video:  alto 468 px de 720 ({100 * 468 / 720:.1f}% del alto), '
          f'ancho 880 px de 1280 ({100 * 880 / 1280:.1f}% del ancho)')
    print(f'            aspecto {880 / 468:.3f}, estrechamiento '
          f'{845 / 880:.3f}')
    print(f'  emulador: alto {int(np.median(alto))} px de 224 '
          f'({100 * np.median(alto) / 224:.1f}% del alto)')
    print(f'            ancho {int(np.median(wb))} px de 256 '
          f'({100 * np.median(wb) / 256:.1f}% del ancho)')
    print(f'            aspecto {np.median(wb) / np.median(alto):.3f}, '
          f'estrechamiento {np.median(wa) / np.median(wb):.3f}')
    print()
    print('  Si los estre-chimientos coinciden, el video y el emulador muestran')
    print('  la MISMA vista y la diferencia de aspecto es un estirado')
    print('  horizontal del video (de 1280x720 frente a 256x224).')


if __name__ == '__main__':
    main()