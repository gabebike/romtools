"""
diagnostico.py - POR QUE FALLAN LOS PIXELES QUE FALLAN.

Se decodifica con la mejor hipotesis y se mira cada pixel que NO coincide, con
quien lo pinta, con que paleta, y que color da la SNES de verdad. Con eso se
distinguen tres casos, y cada uno apunta a un fallo distinto:

  A) el color de la SNES NO ESTA en la paleta del objeto que lo pinta
     -> el objeto que va encima no es el que creia (orden) o la paleta mal

  B) el color SI esta, pero en otro indice del mismo tile
     -> el tile se esta leyendo mal (disposicion o direccion)

  C) el objeto que pinta mi decodificacion deberia ser transparente ahi
     -> el tamano del sprite esta mal
"""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import sprites_rom as SR   # noqa: E402
from sweep_sprites import render   # noqa: E402

DATOS = Path(r'K:\Documents\Mesen2\LuaScriptData\Example')
ORDEN = 'invertido'
DISP = 'filas'
PALBASE = 128


def quien_pinta(objs, x, y, orden, disp):
    """El ultimo objeto (en orden de pintado) que cubre (x,y) con algo."""
    seq = objs if orden == 'normal' else list(reversed(objs))
    ultimo = None
    for o in seq:
        ancho = alto = 16 if o['grande'] else 8
        if o['x'] <= x < o['x'] + ancho and o['y'] <= y < o['y'] + alto:
            ultimo = o
    return ultimo


def main():
    oam, cgram, vram = SR.leer_datos()
    ruta_oam = DATOS / 'oam_f30.bin'
    if ruta_oam.exists():
        oam = ruta_oam.read_bytes()
    objs = SR.objetos(oam)
    pan = Image.open(DATOS / 'pantalla30.png').convert('RGB')
    if pan.size != (256, 224):
        pan = pan.resize((256, 224), Image.NEAREST)
    pan = np.asarray(pan).astype(int)

    a, m = render(objs, cgram, vram, ORDEN, DISP, PALBASE)
    malos = m & (np.abs(a - pan).sum(axis=2) > 0)
    print(f'pixeles de sprite: {int(m.sum())}   mal: {int(malos.sum())}')

    paletas = {}
    for p in range(8):
        paletas[p] = [SR.color(cgram, PALBASE + p * 16 + k) for k in range(16)]

    casos = Counter()
    ejemplos = {}
    ys, xs = np.nonzero(malos)
    for x, y in zip(xs, ys):
        o = quien_pinta(objs, int(x), int(y), ORDEN, DISP)
        if o is None:
            casos['nadie pinta'] += 1
            continue
        real = tuple(int(v) for v in pan[y, x])
        mio = tuple(int(v) for v in a[y, x])
        pal = paletas[o['pal']]
        if real in pal:
            k_real = pal.index(real)
        else:
            k_real = -1
        if mio in pal:
            k_mio = pal.index(mio)
        else:
            k_mio = -1
        if k_real < 0:
            caso = 'el color real NO esta en la paleta del objeto'
        elif k_mio == k_real:
            caso = 'mismo indice: el objeto que pinta NO es ese'
        else:
            caso = f'indice {k_mio} donde deberia ser {k_real}: TILE MAL'
        casos[caso] += 1
        ejemplos.setdefault(caso, []).append(
            (int(x), int(y), o['idx'], o['pal'], o['tile'], real, mio,
             k_real, k_mio))

    print()
    for k, v in casos.most_common():
        print(f'  {v:4d}  {k}')
        for e in ejemplos.get(k, [])[:6]:
            print(f'          xy=({e[0]},{e[1]}) obj{e[2]} pal{e[3]} '
                  f'tile{e[4]} real={e[5]} mio={e[6]} '
                  f'indice real={e[7]} mio={e[8]}')

    # ¿que colores de la pantalla NO estan en NINGUNA paleta de sprites?
    print('\n=== colores de la pantalla que no estan en ninguna paleta ===')
    todo = {}
    for p in range(8):
        for k, c in enumerate(paletas[p]):
            todo.setdefault(c, []).append((p, k))
    malos_col = Counter()
    for x, y in zip(xs, ys):
        real = tuple(int(v) for v in pan[y, x])
        if real not in todo:
            malos_col[real] += 1
    for c, n in malos_col.most_common(10):
        print(f'  {c}: {n} pixeles  (no en ninguna paleta de sprites)')


if __name__ == '__main__':
    main()
