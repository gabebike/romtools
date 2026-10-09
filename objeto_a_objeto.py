"""
objeto_a_objeto.py - PINTA CADA OBJETO POR SEPARADO, PARA VER QUIEN PINTA QUÉ.

El cotejo con la pantalla da el 60 % y el fallo esta en el torso del
jugador: sale blanco donde la SNES lo pinta rojo. Como el jugador esta hecho
de cuatro sprites superpuestos (17, 18 con la paleta 4 y 19, 20 con la 5),
aqui se pinta cada uno SOLO, en una tira, para ver que aporta cada uno y
decidir cual de las dos hipotesis (tamano, paleta, orden) esta mal.

Al lado va el recorte de la misma zona de pantalla.png, ampliado, que es la
verdad.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import sprites_rom as SR  # noqa: E402

DATOS = Path(r'K:\Documents\Mesen2\LuaScriptData\Example')
ZONA = (132, 170, 168, 216)      # alrededor del jugador de cerca
GRUPO = [16, 17, 18, 19, 20, 21, 22, 8, 9]
ZONA_LEJOS = (44, 12, 70, 52)
GRUPO_LEJOS = [80, 81, 82, 83, 84]


def pintar_objeto(o, cgram, vram, lado):
    img = Image.new('RGBA', (256, 224), (0, 0, 0, 0))
    px = img.load()
    ancho = alto = lado if o['grande'] else 8
    nx, ny = ancho // 8, alto // 8
    for fy in range(ny):
        for fx in range(nx):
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
                    sx, sy = o['x'] + lx, o['y'] + ly
                    if not (0 <= sx < 256 and 0 <= sy < 224):
                        continue
                    c = SR.color(cgram, 128 + o['pal'] * 16 + v)
                    px[sx, sy] = (c[0], c[1], c[2], 255)
    return img


def main():
    oam, cgram, vram = SR.leer_datos()
    objs = SR.objetos(oam)
    pan = Image.open(DATOS / 'pantalla.png').convert('RGB')
    if pan.size != (256, 224):
        pan = pan.resize((256, 224), Image.NEAREST)

    for nom, zona, grupo in (('cerca', ZONA, GRUPO), ('lejos', ZONA_LEJOS,
                                                     GRUPO_LEJOS)):
        x0, y0, x1, y1 = zona
        w, h = x1 - x0, y1 - y0
        f = 8
        tiras = []
        # la verdad
        tiras.append(('PANTALLA', pan.crop(zona)))
        for i in grupo:
            o = objs[i]
            img = pintar_objeto(o, cgram, vram, 16)
            tiras.append((f'obj{i} p{o["pal"]} t{o["tile"]}', img.crop(zona)))
            # y solo el recorte con fondo gris para ver lo transparente
        # montaje
        ancho_total = 0
        for _, im in tiras:
            ancho_total += im.width * f + 12
        lienzo = Image.new('RGB', (ancho_total, h * f + 40), (40, 40, 40))
        d = ImageDraw.Draw(lienzo)
        x = 0
        for etiqueta, im in tiras:
            grande = im.resize((im.width * f, im.height * f), Image.NEAREST)
            fondo = Image.new('RGBA', grande.size, (60, 60, 60, 255))
            fondo.alpha_composite(grande.convert('RGBA'))
            lienzo.paste(fondo.convert('RGB'), (x, 30))
            d.text((x + 4, 8), etiqueta, fill=(255, 255, 0))
            x += grande.width + 12
        ruta = SR.SALIDA / f'objetos_{nom}.png'
        lienzo.save(ruta)
        print(f'-> {ruta}')


if __name__ == '__main__':
    main()
