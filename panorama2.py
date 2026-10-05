"""
panorama2.py - El centro de la pista, bien medido. ¿Hay paneo o no?

EL ERROR DE panorama.py
======================
Buscaba los laterales como "columnas con mas de 60 píxeles blancos" y se
quedaba con la primera y la última. Pero la línea central de saque (x=127-128)
es blanca en muchisimas filas, así que en 451 capturas detectable la única
columna que surpassing el umbral era esa. De ahi salia un "ancho de 2 px" y un
"centro" que se movia 63 px solo porque en algunos frames se detectaban otras
dos columnas.

AQUI
====
Los laterales se buscan POR FILA, como en simetria.py, que ya esta validado:
en una banda de filas (la mitad cercana de la pista) se toman los blancos
verticales mas a la izquierda y mas a la derecha, y se promedian entre las
filas de la banda. Si la camara panea, esa pareja se desplaza.

ADEMAS se mira lo que el usuario describe: que la camara muestra lo que hay
FUERA del recuadro. Eso se ve si el lateral mas lejano se acerca al borde de
la pantalla, o si aparecen lineas de la pista a ambos lados del todo.
"""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DIR = Path(r'K:\Documents\Mesen2\LuaScriptData\captura')

# banda de filas: entre la red y la linea de servicio cercana, donde los
# laterales estan limpios
BANDA = range(130, 172, 4)


def medir(img):
    """(izq, der, centro) de los laterales en la banda, o None."""
    H, W = img.shape[:2]
    blanco = np.all(img >= 250, axis=2)
    izqs, ders = [], []
    for y in BANDA:
        xs = np.nonzero(blanco[y])[0]
        if len(xs) < 2:
            continue
        # descartar los bordes de la pantalla: a 0 y a W-1 no son laterales
        for x in xs:
            if 8 <= x <= W - 9:
                izqs.append(x)
                break
        for x in xs[::-1]:
            if 8 <= x <= W - 9:
                ders.append(x)
                break
    if len(izqs) < 4 or len(ders) < 4:
        return None
    # la mediana de la banda, y el recorrido dentro de la banda
    return (float(np.median(izqs)), float(np.median(ders)),
            int(np.percentile(izqs, 90) - np.percentile(izqs, 10)),
            int(np.percentile(ders, 90) - np.percentile(ders, 10)))


def main():
    frames = sorted(int(p.stem[1:]) for p in DIR.glob('f*.png')
                    if p.stem[1:].isdigit())
    sel = frames[::max(1, len(frames) // 400)]
    print(f'capturas: {len(frames)}  muestreadas: {len(sel)}')
    print()

    filas = []
    for fr in sel:
        img = np.asarray(Image.open(DIR / f'f{fr}.png').convert('RGB'))
        r = medir(img)
        if r:
            filas.append((fr, *r))

    if not filas:
        print('  ninguna captura con laterales en la banda')
        return

    izq = np.array([f[1] for f in filas])
    der = np.array([f[2] for f in filas])
    cen = (izq + der) / 2
    sep = der - izq

    print('=' * 72)
    print('LOS LATERALES EN LA BANDA DE FILAS')
    print('=' * 72)
    print()
    print(f'  capturas medidas: {len(filas)} de {len(sel)}')
    print(f'  lateral izquierdo: mediana {np.median(izq):.1f}  '
          f'rango {izq.min():.0f}-{izq.max():.0f}')
    print(f'  lateral derecho  : mediana {np.median(der):.1f}  '
          f'rango {der.min():.0f}-{der.max():.0f}')
    print(f'  separacion       : mediana {np.median(sep):.1f}  '
          f'rango {sep.min():.0f}-{sep.max():.0f}')
    print()
    print(f'  centro           : mediana {np.median(cen):.1f}  '
          f'rango {cen.min():.1f}-{cen.max():.1f}  '
          f'recorrido {cen.max() - cen.min():.1f} px')
    print()
    print('  reparto del centro (los mas frecuentes):')
    for v, n in Counter(cen.tolist()).most_common(8):
        print(f'    {v:7.1f}  x{n:4d}  {"#" * min(56, n // 3)}')
    print()

    # ¿coherencia interna? Si los laterales se mueven pero la separacion no,
    # es un paneo. Si se mueven los dos, es un zoom.
    print('=' * 72)
    print('¿PANE O ZOOM?')
    print('=' * 72)
    print()
    d_cen = cen.max() - cen.min()
    d_sep = sep.max() - sep.min()
    print(f'  recorrido del centro:   {d_cen:6.1f} px')
    print(f'  recorrido de la separ.: {d_sep:6.1f} px')
    print()
    if d_sep < 3 and d_cen < 3:
        print('  Ni el centro ni el ancho se mueven: la camara esta QUIETA')
        print('  en estas capturas. No hay evidencia de paneo aqui.')
    elif d_sep < 3 and d_cen >= 3:
        print('  El ancho no se mueve pero el centro si: PANEO LATERAL.')
    elif d_sep >= 3:
        print('  El ancho se mueve: hay ZOOM ademas de lo que sea.')
    print()

    print('=' * 72)
    print('¿SE VE ALGO FUERA DEL RECUADRO?')
    print('=' * 72)
    print()
    print(f'  el lateral mas a la izquierda llega a x = {izq.min():.0f}')
    print(f'  el lateral mas a la derecha  llega a x = {der.max():.0f}')
    print(f'  pantalla: 0-255')
    print()
    if izq.min() <= 10 or der.max() >= 245:
        print('  ALGUN lateral llega al borde de la pantalla: la pista se sale')
        print('  del encuadre. Eso es exactamente lo del panorama.')
    else:
        print('  Ningun lateral llega al borde: la pista cabe entera.')
    print()
    print('  OJO: estas capturas son de PARTIDO. Si la camara panea, lo hace')
    print('  en otro momento (la panoramica previa al partido). Con 30 s de')
    print('  partido no se ve. Habria que pillar ese momento en el emulador o')
    print('  medirlo en el video.')


if __name__ == '__main__':
    main()
