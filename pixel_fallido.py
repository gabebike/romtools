"""
pixel_fallido.py - QUE PIXELES CONCRETOS SIGUEN SIN CUADRAR, Y CON QUE COLOR.

Con la decodificacion validada (tiles, paleta en bits 1-3, fila +16 y X de la
OAM tal cual) el frame 1 sale 800 exactos de 868 pixeles pintados. Aqui se
lista uno a uno los que fallan, con su posicion, el color que pinto yo y el
que hay de verdad en pantalla, para ver si es un tile que no es, un objeto
que tapa a otro o un color de paleta.

Uso:  python pixel_fallido.py [frame]  ->  por omision, el frame 1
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

DATOS = Path(r'R:\Documents\Mesen2\LuaScriptData\Example')
PALBASE = 128


def pintar(o, cgram, vram):
    """El objeto en su sitio, con el tamano del bit de la OAM."""
    ancho, alto = (16, 16) if o['grande'] else (8, 8)
    img = Image.new('RGBA', (256, 224), (0, 0, 0, 0))
    px = img.load()
    for fy in range(alto // 8):
        for fx in range(ancho // 8):
            t = o['tile'] + fy * SR.FILA_ENTRE_FILAS + fx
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
                        ly = alto - 1 - ly
                    sx, sy = o['x'] + lx, o['y'] + ly
                    if not (0 <= sx < 256 and 0 <= sy < 224):
                        continue
                    c = SR.color(cgram, PALBASE + o['pal'] * 16 + v)
                    px[sx, sy] = (c[0], c[1], c[2], 255)
    return (np.asarray(img.convert('RGB')).astype(int),
            np.asarray(img.split()[-1]) > 0)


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
    colores_sprite = {c for p in range(8) for c in paletas[p]}

    def quien(color):
        """A que paleta de sprites pertenece este color (o ninguno)."""
        c = tuple(int(v) for v in color)
        ps = [p for p in range(8) if c in paletas[p]]
        return '/'.join(f'pal{p}[{paletas[p].index(c)}]' for p in ps) or 'FONDO'

    vivos = [o for o in objs
             if (o['x'] or o['y'] or o['attr']) and o['y'] < 224]

    # se compone de arriba abajo: el objeto de indice menor pinta encima
    capas = []
    for o in vivos:
        i = o['idx']
        x = o['x'] - 512 if o['x'] >= 256 else o['x']
        a, m = pintar({**o, 'x': x}, cgram, vram)
        if m.any():
            capas.append((i, a, m))

    visto = np.zeros((224, 256), dtype=bool)
    # quien pinta cada pixel: se recorre de indice bajo a alto, porque en la
    # OAM el indice menor es el que queda ENCIMA (obj80 tapa a obj82)
    dueno = np.full((224, 256), -1, dtype=int)
    for i, a, m in capas:
        sel = m & ~visto
        dueno[sel] = i
        visto |= m

    print(f'=== frame {n}: pixeles que no cuadran ===')
    total_fallidos = 0
    for o in vivos:
        i = o['idx']
        x = o['x'] - 512 if o['x'] >= 256 else o['x']
        a, m = pintar({**o, 'x': x}, cgram, vram)
        if not m.any():
            continue
        mio = (np.abs(a - pan).sum(axis=2) == 0)
        falla = m & (dueno == i) & ~mio
        n_falla = int(falla.sum())
        total_fallidos += n_falla
        if not n_falla:
            continue
        ys, xs = np.nonzero(falla)
        print(f'\nobj{i:3d}  {n_falla} pixeles  '
              f'(mi color / color de pantalla y a que paleta pertenece)')
        for k in range(len(ys)):
            y, xx = int(ys[k]), int(xs[k])
            print(f'   ({xx:3d},{y:3d})  '
                  f'{tuple(int(v) for v in a[y, xx])} -> '
                  f'{tuple(int(v) for v in pan[y, xx])}  '
                  f'{quien(pan[y, xx])}')
    print(f'\ntotal que no cuadran: {total_fallidos}')


if __name__ == '__main__':
    main()
