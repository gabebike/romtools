"""
sobran.py - QUE COLOR DE PANTALLA NO PINTA NINGUN OBJETO.

`ajuste_global.py` dice que de los pixeles pintados solo 5 no cuadran, pero
que quedan 2399 pixeles "de sprite" de la pantalla sin pintar. La mayoria son
mentira: las lineas de la cancha son grises y el gris tambien esta en las
paletas de sprites, asi que se cuentan como sprite sin serlo. Aqui se agrupan
esos pixeles POR COLOR para separar el ruido (pista) de lo que si puede faltar
(debajo de los pies, la sombra, el publico).

Uso:  python sobran.py [frame]   -> por omision, frame 1
"""
from __future__ import annotations

import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import sprites_rom as SR   # noqa: E402

DATOS = Path(r'K:\Documents\Mesen2\LuaScriptData\Example')
PALBASE = 128


def main() -> None:
    n = sys.argv[1] if len(sys.argv) > 1 else '1'
    oam, cgram, vram = SR.leer_datos()
    ruta = DATOS / f'oam6_f{n}.bin'
    if ruta.exists():
        oam = ruta.read_bytes()
    objs = SR.objetos(oam)

    pan = Image.open(DATOS / f'pantalla6_f{n}.png').convert('RGB')
    if pan.size != (256, 224):
        pan = pan.resize((256, 224), Image.NEAREST)
    pan = np.asarray(pan).astype(int)

    paletas = [[SR.color(cgram, PALBASE + p * 16 + k) for k in range(16)]
               for p in range(8)]
    colores_sprite = set()
    for p in range(8):
        for c in paletas[p][1:]:
            colores_sprite.add(tuple(int(v) for v in c))

    # mascara de todo lo que pintan los objetos (tamano del bit, X de la OAM
    # con los 9 bits, y el -512 de los objetos 64,65,66)
    pintado = np.zeros((224, 256), dtype=bool)
    for o in objs:
        if not (o['x'] or o['y'] or o['attr']) or o['y'] >= 224:
            continue
        ancho, alto = (16, 16) if o['grande'] else (8, 8)
        for fy in range(alto // 8):
            for fx in range(ancho // 8):
                t = o['tile'] + fy * SR.FILA_ENTRE_FILAS + fx
                pat = SR.tile_4bpp(vram, SR.addr_tile(t))
                if pat is None:
                    continue
                for yy in range(8):
                    for xx in range(8):
                        if int(pat[yy, xx]) == 0:
                            continue
                        lx, ly = fx * 8 + xx, fy * 8 + yy
                        if o['hflip']:
                            lx = ancho - 1 - lx
                        if o['vflip']:
                            ly = alto - 1 - ly
                        sx = (o['x'] - 512 if o['x'] >= 256 else o['x']) + lx
                        sy = o['y'] + ly
                        if 0 <= sx < 256 and 0 <= sy < 224:
                            pintado[sy, sx] = True

    sobran = np.zeros((224, 256), dtype=bool)
    for y in range(224):
        for x in range(256):
            if tuple(int(v) for v in pan[y, x]) in colores_sprite:
                sobran[y, x] = not pintado[y, x]

    total = int(sobran.sum())
    print(f'=== frame {n}: {total} pixeles con color de sprite sin pintar ===')

    cuenta = Counter()
    cajas = defaultdict(lambda: [255, 223, 0, 0])
    for y, x in zip(*np.nonzero(sobran)):
        c = tuple(int(v) for v in pan[y, x])
        cuenta[c] += 1
        b = cajas[c]
        b[0], b[1] = min(b[0], x), min(b[1], y)
        b[2], b[3] = max(b[2], x), max(b[3], y)

    print('\npor color (mas repetidos), con su caja en pantalla:')
    for c, n_px in cuenta.most_common(14):
        b = cajas[c]
        # en que paleta(s) esta ese color
        donde = [p for p in range(8) if c in paletas[p]]
        pal = ','.join(f'p{p}[{paletas[p].index(c)}]' for p in donde)
        print(f'  {c}  {n_px:5d} px   caja x{b[0]}-{b[2]} y{b[1]}-{b[3]}'
              f'   {pal}')


if __name__ == '__main__':
    main()
