"""
panorama.py - ¿SE MUEVE LA CAMARA LATERALMENTE EN LAS CAPTURAS?

POR QUE
=======
Antes conclui que "la camara NO se mueve" porque la altura de la pista era de
158 px constantes y los laterales salian centrados en x=127,5. Eso descarta un
ZOOM, pero NO descarta un desplazamiento lateral: un paneo horizontal deja la
altura igual y lo que se mueve es la posicion horizontal de la pista.

El usuario afirma que la camara se desplaza hacia los lados segun donde vaya
la pelota, y que en la panoramica de antes de empezar se ve lo que hay fuera
del recuadro. Si eso es cierto, mi calibracion de la camara esta incompleta y
hay que rehacerla.

METODO
======
Para cada captura se localizan los laterales (los blancos verticales largos) y
se mira:
    - la separacion (ancho de la pista): eso NO cambia con un paneo, solo con
      un zoom. Debe ser constante.
    - el CENTRO: eso es lo que se mueve con un paneo.

Si el centro se mueve, hay camara panoramica y ademas de mi medicion.
Ademas se mira el ancho de la PISTA COMPLETA en la fila de la red: si la
camara muestra mas alla de los laterales de juego, la pista en pantalla sera
mas ancha que la de juego, y eso tambien lo delata.
"""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DIR = Path(r'K:\Documents\Mesen2\LuaScriptData\captura')


def laterales(blanco, W, H):
    """Blancos verticales de 1-3 px que cruzan muchas filas."""
    cols = blanco.sum(axis=0)
    return [x for x in range(W) if cols[x] > 60]


def main():
    frames = sorted(int(p.stem[1:]) for p in DIR.glob('f*.png')
                    if p.stem[1:].isdigit())
    print(f'capturas: {len(frames)}  f{frames[0]}..f{frames[-1]}')
    print()
    print('Midiendo el CENTRO de la pista y su ANCHO en cada captura.')
    print()

    centros, anchos, filas_captura = [], [], []
    paso = max(1, len(frames) // 400)
    sel = frames[::paso]
    for fr in sel:
        img = np.asarray(Image.open(DIR / f'f{fr}.png').convert('RGB'))
        H, W = img.shape[:2]
        blanco = np.all(img >= 250, axis=2)
        xs = laterales(blanco, W, H)
        if len(xs) < 2:
            continue
        izq, der = xs[0], xs[-1]
        centros.append((izq + der) / 2)
        anchos.append(der - izq + 1)
        filas_captura.append(fr)

    if not centros:
        print('  ninguna captura con laterales reconocibles')
        return

    c = np.array(centros)
    a = np.array(anchos)

    print('=' * 70)
    print('EL CENTRO DE LA PISTA (x)')
    print('=' * 70)
    print()
    print(f'  capturas medidas: {len(c)}')
    print(f'  mediana {np.median(c):.1f}   min {c.min():.1f}   max {c.max():.1f}')
    print(f'  recorrido: {c.max() - c.min():.1f} px')
    print()
    print('  reparto por valor (los 12 mas frecuentes):')
    for v, n in Counter(c.tolist()).most_common(12):
        print(f'    centro {v:7.1f}  x{n:4d}  {"#" * min(60, n // 3)}')
    print()
    print('=' * 70)
    print('EL ANCHO DE LA PISTA (px)')
    print('=' * 70)
    print()
    print(f'  mediana {np.median(a):.1f}   min {a.min()}   max {a.max()}')
    print(f'  recorrido: {a.max() - a.min()} px')
    print()
    print('  reparto por valor:')
    for v, n in Counter(a.tolist()).most_common(10):
        print(f'    ancho {v:7.0f}  x{n:4d}  {"#" * min(60, n // 3)}')
    print()
    print('=' * 70)
    print('LECTURA')
    print('=' * 70)
    print()
    if c.max() - c.min() < 2:
        print('  El centro NO se mueve en estas capturas: no hay paneo aqui.')
        print('  Esto solo dice que en ESTAS capturas la camara no panea.')
        print('  Habria que mirar si el juego panea en otro momento (la')
        print('  panoramica previa, por ejemplo), que es lo que describe el')
        print('  usuario y que no puede pasar en 30 s de partido.')
    else:
        print('  El centro SE MUEVE: hay camara panoramica.')
        print(f'  Recorrido de {c.max() - c.min():.1f} px.')
    print()
    if a.max() - a.min() <= 2:
        print('  El ancho es constante: no hay zoom, solo desplazamiento.')


if __name__ == '__main__':
    main()
