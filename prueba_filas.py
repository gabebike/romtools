"""
prueba_filas.py - CADA FILA DE CADA OBJETO, CONTRA LA PANTALLA, UNA A UNA.

La OAM del jugador de cerca reparte los tiles 0,2,4,6 entre cuatro objetos
grandes en (139,177), (139,193), (141,179) y (141,195). Con el orden de filas
de 16x16, eso pone los tiles 6,7 DOS VECES en pantalla (en la fila de abajo
del 19 y en la de arriba del 20), y la pantalla no puede ser las dos cosas.

Aquí no se interpreta nada: se pinta cada fila suelta en su sitio y se cuentan
los pixeles que calzan exactos con la pantalla y los que caen sobre fondo. Asi
se ve cuales filas existen de verdad y en que objeto.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import sprites_rom as SR   # noqa: E402

DATOS = Path(r'K:\Documents\Mesen2\LuaScriptData\Example')
PALBASE = 128

# (que, tile, paleta, x, y)
CASOS = [
    ('obj17 fila de arriba t0,t1', [0, 1], 4, 139, 177),
    ('obj17 fila de abajo  t2,t3', [2, 3], 4, 139, 185),
    ('obj19 fila de arriba t4,t5', [4, 5], 5, 141, 179),
    ('obj19 fila de abajo  t6,t7', [6, 7], 5, 141, 187),
    ('obj20 fila de arriba t6,t7', [6, 7], 5, 141, 195),
    ('obj20 fila de abajo  t8,t9', [8, 9], 5, 141, 203),
    ('obj18 fila de arriba t2,t3', [2, 3], 4, 139, 193),
    ('obj18 fila de abajo  t4,t5', [4, 5], 4, 139, 201),
    ('obj16 fila de arriba t10,11', [10, 11], 4, 145, 197),
    ('obj16 fila de abajo  t12,13', [12, 13], 4, 145, 205),
]


def pintar_fila(vram, cgram, tiles, pal, x, y):
    img = Image.new('RGBA', (256, 224), (0, 0, 0, 0))
    px = img.load()
    for i, t in enumerate(tiles):
        pat = SR.tile_4bpp(vram, SR.addr_tile(t))
        if pat is None:
            continue
        for yy in range(8):
            for xx in range(8):
                v = int(pat[yy, xx])
                if v == 0:
                    continue
                sx, sy = x + i * 8 + xx, y + yy
                if not (0 <= sx < 256 and 0 <= sy < 224):
                    continue
                c = SR.color(cgram, PALBASE + pal * 16 + v)
                px[sx, sy] = (c[0], c[1], c[2], 255)
    a = np.asarray(img.convert('RGB')).astype(int)
    m = np.asarray(img.split()[-1]) > 0
    return a, m


def main() -> None:
    oam, cgram, vram = SR.leer_datos()

    pan = Image.open(DATOS / 'pantalla30.png').convert('RGB')
    if pan.size != (256, 224):
        pan = pan.resize((256, 224), Image.NEAREST)
    pan = np.asarray(pan).astype(int)

    paletas = [[SR.color(cgram, PALBASE + p * 16 + k) for k in range(16)]
               for p in range(8)]
    colores_sprite = {c for p in range(8) for c in paletas[p]}
    fondo = set()
    for y in range(224):
        for x in range(256):
            c = tuple(int(v) for v in pan[y, x])
            if c not in colores_sprite:
                fondo.add(c)

    print(f'{"fila":32} {"pix":>4} {"calzan":>7} {"fondo":>6} '
          f'{"otrocolor":>10}  nota')
    for nombre, tiles, pal, x, y in CASOS:
        a, m = pintar_fila(vram, cgram, tiles, pal, x, y)
        if not m.any():
            print(f'{nombre:32} {"":>4} {"":>7} {"":>6} {"":>10}  '
                  f'NO PINTA (tile vacio)')
            continue
        col = [tuple(int(v) for v in c) for c in pan[m]]
        calzan = sum(1 for t in col if t in paletas[pal])
        sobre_fondo = sum(1 for t in col if t in fondo)
        otro = int(m.sum()) - calzan - sobre_fondo
        nota = ''
        if sobre_fondo > calzan:
            nota = 'CAE MAS SOBRE FONDO QUE SOBRE SPRITE'
        print(f'{nombre:32} {int(m.sum()):4d} {calzan:7d} '
              f'{sobre_fondo:6d} {otro:10d}  {nota}')


if __name__ == '__main__':
    main()
