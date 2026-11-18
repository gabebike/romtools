"""
objeto_por_objeto.py - PARA CADA OBJETO SOLO: TAMANO Y DESPLAZAMIENTO.

La decodificacion da ~53 % y el mapa de texto muestra que la cabeza del
jugador lejano calza EXACTA (todo '='), mientras que el cuerpo esta en su
sitio pero con LOS COLORES EQUIVOCADOS. Eso se puede deber a tres cosas, y
para cada objeto se comprueba por separado:

  1. TAMANO: ¿el objeto es de 8x8 o de 16x16? (el bit de tamano de la OAM
     dice una cosa, pero el registro $2101, que decide que significa ese bit,
     no se puede leer)
  2. DESPLAZAMIENTO: ¿la x,y es la que pinta la SNES? Si el sprite estuviera
     desplazado un pixel, la cabeza calzaria y el cuerpo no.
  3. PALETA: si con el tamano y el desplazamiento buenos siguen saliendo
     colores que no son de la paleta del objeto, el fallo es al leer el tile.

EL CRITERIO
===========
Se pinta SOLO ese objeto, se le mueve por todos los (dx,dy) de -4 a 4, y se
mira en pantalla: si el pixel que pinto yo cae sobre un color que ESTA en la
paleta del objeto, es buena senal; si cae sobre un color que no esta en
ninguna paleta de sprites (o sea, fondo), es mala. Se queda el tamano y el
desplazamiento que mas buena senal y menos mala dan.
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
OBJETOS = [8, 9, 16, 17, 18, 19, 20, 21, 22, 56, 57, 58, 59, 60,
           64, 65, 66, 80, 81, 82, 83, 84]


def pintar(o, cgram, vram, ancho, alto, dx=0, dy=0):
    """Solo este objeto, en su tamano y desplazamiento."""
    img = Image.new('RGBA', (256, 224), (0, 0, 0, 0))
    px = img.load()
    nx, ny = ancho // 8, alto // 8
    for fy in range(ny):
        for fx in range(nx):
            if fy * nx + fx >= nx * ny:
                continue
            t = o['tile'] + fy * nx + fx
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
                    sx, sy = o['x'] + dx + lx, o['y'] + dy + ly
                    if not (0 <= sx < 256 and 0 <= sy < 224):
                        continue
                    c = SR.color(cgram, PALBASE + o['pal'] * 16 + v)
                    px[sx, sy] = (c[0], c[1], c[2], 255)
    a = np.asarray(img.convert('RGB')).astype(int)
    m = np.asarray(img.split()[-1]) > 0
    return a, m


def main() -> None:
    oam, cgram, vram = SR.leer_datos()
    ruta = DATOS / 'oam_f30.bin'
    if ruta.exists():
        oam = ruta.read_bytes()
    objs = SR.objetos(oam)

    pan = Image.open(DATOS / 'pantalla30.png').convert('RGB')
    if pan.size != (256, 224):
        pan = pan.resize((256, 224), Image.NEAREST)
    pan = np.asarray(pan).astype(int)

    # todos los colores de las 8 paletas de sprites, y todos los de las 8 de
    # fondo, para saber que es fondo y que es sprite
    paletas = [[SR.color(cgram, PALBASE + p * 16 + k) for k in range(16)]
               for p in range(8)]
    fondo = {tuple(int(v) for v in pan[y, x])
             for y in range(224) for x in range(256)}
    solo_sprite = set()
    for p in range(8):
        for c in paletas[p]:
            if c in fondo:
                fondo.discard(c)
            else:
                solo_sprite.add(c)

    cab = ('{:>4} {:>4} {:>3} {:>4}  {:>7} {:>3} {:>3}  {:>6} {:>5}   nota'
           .format('idx', 'obj', 'pal', 'tile', 'tam', 'dx', 'dy',
                   'buena', 'mala'))
    print(cab)
    for i in OBJETOS:
        o = objs[i]
        mejor = None
        for ancho, alto in ((8, 8), (16, 16), (8, 16), (16, 8)):
            if ancho == 8 and alto == 8 and not o['grande']:
                pass
            for dx in range(-3, 4):
                for dy in range(-3, 4):
                    a, m = pintar(o, cgram, vram, ancho, alto, dx, dy)
                    if not m.any():
                        continue
                    col = pan[m]
                    tup = [tuple(int(v) for v in c) for c in col]
                    # buena: el color de pantalla esta en la paleta del obj
                    buena = sum(1 for t in tup if t in paletas[o['pal']])
                    # mala: es fondo (no esta en ninguna paleta de sprites)
                    mala = sum(1 for t in tup if t in fondo)
                    nota = (buena - 3 * mala)
                    if mejor is None or nota > mejor[0]:
                        mejor = (nota, ancho, alto, dx, dy, buena, mala)
        _, ancho, alto, dx, dy, buena, mala = mejor
        marca = ''
        if (ancho, alto) != ((16, 16) if o['grande'] else (8, 8)):
            marca = ' TAMANO distinto del bit'
        if (dx, dy) != (0, 0):
            marca += ' DESPLAZADO'
        print(f'{i:4d} {o["idx"]:4d} {o["pal"]:3d} {o["tile"]:4d}  '
              f'{ancho}x{alto:<4} {dx:3d} {dy:3d}  {buena:6d} {mala:5d}{marca}')


if __name__ == '__main__':
    main()
