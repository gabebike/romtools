"""
sweep_sprites.py - PROBAR LAS HIPOTESIS DE DECODIFICACION UNA A UNA.

La decodificacion tiene 58 % de pixeles identicos, o sea que FALLA en alguna
parte, y a ojo no se ve cual es: el torso sale blanco donde la SNES lo pinta
rojo. Hay cuatro decisiones que se han tomado sin poder comprobarlas:

  1. EL ORDEN: en la SNES el objeto de MENOR INDICE va delante. Se ha probado
     lo contrario y mejoro, pero contra una captura que no era del mismo
     frame, o sea que no valia.
  2. LA DISPOSICION de los tiles de un sprite de 16x16: por filas (0 1 / 2 3)
     o por columnas (0 2 / 1 3).
  3. LA PALETA: los sprites usan la CGRAM 128-255 (paletas 0-7 de sprites),
     pero se prueba tambien desde 0.
  4. EL VOLTEO: si el bit de volteo se aplica al sprite entero o al tile.

Se prueban todas las combinaciones contra pantalla.png, que salio del MISMO
frame que la OAM, y se queda la que mas pixeles da identicos.
"""
from __future__ import annotations

import itertools
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import sprites_rom as SR  # noqa: E402

EJEMPLOS = [
    (132, 170, 165, 218),
    (44, 12, 66, 50),
    (0, 60, 20, 112),
]


def render(objs, cgram, vram, orden, disp, palbase):
    img = Image.new('RGBA', (256, 224), (0, 0, 0, 0))
    px = img.load()
    seq = objs if orden == 'normal' else list(reversed(objs))
    for o in seq:
        if not (o['tile'] or o['pal'] or (o['yb'] & 0xFC)):
            continue
        ancho = alto = 16 if o['grande'] else 8
        nx, ny = ancho // 8, alto // 8
        for fy in range(ny):
            for fx in range(nx):
                if disp == 'filas':
                    t = o['tile'] + fy * nx + fx
                else:
                    t = o['tile'] + fx * ny + fy
                pat = SR.tile_4bpp(vram, SR.addr_tile(t))
                if pat is None:
                    continue
                for yy in range(8):
                    for xx in range(8):
                        v = int(pat[yy, xx])
                        if v == 0:
                            continue
                        lx, ly = fx * 8 + xx, fy * 8 + yy
                        if o['hflip']:
                            lx = ancho - 1 - lx
                        if o['vflip']:
                            alto = alto
                            ly = alto - 1 - ly
                        sx, sy = o['x'] + lx, o['y'] + ly
                        if not (0 <= sx < 256 and 0 <= sy < 224):
                            continue
                        c = SR.color(cgram, palbase + o['pal'] * 16 + v)
                        px[sx, sy] = (c[0], c[1], c[2], 255)
    return np.asarray(img.convert('RGB')).astype(int), \
        np.asarray(img.split()[-1]) > 0


def main():
    oam, cgram, vram = SR.leer_datos()
    objs = SR.objetos(oam)
    pan = Image.open(
        Path(r'R:\Documents\Mesen2\LuaScriptData\Example\pantalla.png')
    ).convert('RGB')
    if pan.size != (256, 224):
        pan = pan.resize((256, 224), Image.NEAREST)
    pan = np.asarray(pan).astype(int)

    filas = []
    for orden, disp, palbase in itertools.product(
            ('normal', 'invertido'), ('filas', 'columnas'), (128, 0)):
        a, m = render(objs, cgram, vram, orden, disp, palbase)
        n = int(m.sum())
        ig = int((np.abs(a[m] - pan[m]).sum(axis=1) == 0).sum())
        pct = 100 * ig / n if n else 0
        filas.append((pct, orden, disp, palbase, a, m))
        print(f'  {pct:6.2f} %  orden={orden:9s} disp={disp:8s} '
              f'paleta base={palbase}   ({ig}/{n})')

    filas.sort(key=lambda f: -f[0])
    mejor = filas[0]
    print(f'\nMEJOR: {mejor[0]:.2f} %  orden={mejor[1]} disp={mejor[2]} '
          f'base={mejor[3]}')

    a, m = mejor[4], mejor[5]
    malos = m & (np.abs(a - pan).sum(axis=2) > 0)
    print(f'pixeles de sprite mal: {int(malos.sum())}')
    if malos.sum():
        ys, xs = np.nonzero(malos)
        print(f'  x {xs.min()}..{xs.max()}  y {ys.min()}..{ys.max()}')
        # agrupados por region
        from collections import Counter
        c = Counter(((int(x) // 16) * 16, (int(y) // 16) * 16)
                    for x, y in zip(xs, ys))
        for k, v in c.most_common(12):
            print(f'    zona {k}: {v} pixeles mal')

    SR.SALIDA.mkdir(exist_ok=True)
    for i, (x0, y0, x1, y1) in enumerate(EJEMPLOS):
        c = Image.fromarray(pan[y0:y1, x0:x1].astype(np.uint8)).resize(
            ((x1 - x0) * 8, (y1 - y0) * 8), Image.NEAREST)
        s = Image.fromarray(a[y0:y1, x0:x1].astype(np.uint8)).resize(
            ((x1 - x0) * 8, (y1 - y0) * 8), Image.NEAREST)
        dos = Image.new('RGB', (c.width * 2 + 16, c.height), (255, 0, 255))
        dos.paste(c, (0, 0))
        dos.paste(s, (c.width + 16, 0))
        dos.save(SR.SALIDA / f'sweep_{i}.png')
        print(f'  -> salida/sweep_{i}.png')


if __name__ == '__main__':
    main()
