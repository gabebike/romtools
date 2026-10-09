"""
barrido_posicion.py - TAMANO Y POSICION DE LOS OBJETOS QUE NO CALZAN.

alinear_objeto.py dejo cuatro objetos que no estan donde dice la OAM:

    obj82 (lejano)  en su sitio 28 bien / 10 mal,  desplazando -1 en x: 86/7
    obj22 (pie)     8 -> 12 con -4 en x
    obj84 (zapato)  10 -> 12 con -2 en x
    obj57 (arbitro) 2 -> 5 con -1,+6

Un desplazamiento entero no lo permite el hardware: la X de la OAM es la que
es. Asi que antes de creerlo hay que mirar si lo que de verdad cambia es el
TAMANO (un objeto 8x16 en vez de 16x16 empieza en la misma X pero ocupa
columnas distintas) o si hay que moverlo. Aqui se cruzan las dos cosas:
los ocho tamanos que sabe la SNES por -4..+4 en x e y, y se imprime el
mejor con su desplazamiento.

El criterio es el de siempre: +1 acierto exacto, -3 pixel sobre fondo, 0
sobre otro color de sprite (que ahi puede haber otro objeto encima).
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
OBJETOS = [82, 22, 84, 57, 16, 65, 19, 59]
TAMANOS = [(8, 8), (16, 16), (8, 16), (16, 8), (32, 32), (16, 32),
           (32, 16), (64, 64)]
ALCANCE = 4
XOFF = {64: -512, 65: -512, 66: -512}


def pintar(o, cgram, vram, tam, x, y):
    img = Image.new('RGBA', (256, 224), (0, 0, 0, 0))
    px = img.load()
    ancho, alto = tam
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
                    sx, sy = x + lx, y + ly
                    if not (0 <= sx < 256 and 0 <= sy < 224):
                        continue
                    c = SR.color(cgram, PALBASE + o['pal'] * 16 + v)
                    px[sx, sy] = (c[0], c[1], c[2], 255)
    a = np.asarray(img.convert('RGB')).astype(int)
    m = np.asarray(img.split()[-1]) > 0
    return a, m


def main() -> None:
    oam, cgram, vram = SR.leer_datos()
    ruta = DATOS / 'oam6_f8.bin'
    if ruta.exists():
        oam = ruta.read_bytes()
    objs = {o['idx']: o for o in SR.objetos(oam)}

    pan = Image.open(DATOS / 'pantalla6_f8.png').convert('RGB')
    if pan.size != (256, 224):
        pan = pan.resize((256, 224), Image.NEAREST)
    pan = np.asarray(pan).astype(int)

    paletas = [[SR.color(cgram, PALBASE + p * 16 + k) for k in range(16)]
               for p in range(8)]
    colores_sprite = {c for p in range(8) for c in paletas[p]}
    fondo_bool = np.zeros((224, 256), dtype=bool)
    for y in range(224):
        for x in range(256):
            if tuple(int(v) for v in pan[y, x]) not in colores_sprite:
                fondo_bool[y, x] = True

    for i in OBJETOS:
        o = objs[i]
        base = (o['x'] + XOFF.get(i, 0), o['y'])
        res = []
        for tam in TAMANOS:
            for dy in range(-ALCANCE, ALCANCE + 1):
                for dx in range(-ALCANCE, ALCANCE + 1):
                    a, m = pintar(o, cgram, vram, tam,
                                  base[0] + dx, base[1] + dy)
                    if not m.any():
                        continue
                    sg = (np.abs(a - pan).sum(axis=2) == 0) & m
                    bien = int(sg.sum())
                    mal = int((m & fondo_bool & ~sg).sum())
                    otro = int(m.sum()) - bien - mal
                    res.append((bien - 3 * mal, dx, dy, tam, bien, mal, otro))
        if not res:
            print(f'obj{i}: NO PINTA NADA')
            continue
        res.sort(key=lambda r: (r[0], -abs(r[1]) - abs(r[2])), reverse=True)
        mejor = res[0]
        en_sitio = [r for r in res
                    if r[3] == TAMANOS[1] and r[1] == 0 and r[2] == 0]
        print(f'obj{i} pal{o["pal"]} tile{o["tile"]} base {base}:')
        if en_sitio:
            r = en_sitio[0]
            print(f'    16x16 en su sitio : puntos {r[0]:4d}  '
                  f'bien {r[4]:3d}  fondo {r[5]:2d}  otro {r[6]:3d}')
        print(f'    MEJOR             : {mejor[3][0]}x{mejor[3][1]} en '
              f'({mejor[1]:+d},{mejor[2]:+d})  puntos {mejor[0]:4d}  '
              f'bien {mejor[4]:3d}  fondo {mejor[5]:2d}  otro {mejor[6]:3d}')
        for r in res[1:6]:
            print(f'      otra opcion     : {r[3][0]}x{r[3][1]} en '
                  f'({r[1]:+d},{r[2]:+d})  puntos {r[0]:4d}  bien {r[4]:3d}  '
                  f'fondo {r[5]:2d}  otro {r[6]:3d}')


if __name__ == '__main__':
    main()
