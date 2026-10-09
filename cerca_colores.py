"""
cerca_colores.py - QUE COLORES HAY EN EL JUGADOR DE CERCA Y DONDE ESTAN.

Para no seguir adivinando: se recorre el trozo de pantalla del jugador de
cerca, se agrupan los pixeles por color exacto, y de cada color se imprime cu-
antos hay y el rectangulo que ocupan. Con eso se sabe, por ejemplo, si la piel
empieza en la fila 184 o en la 187 (que decide que objeto la pinta), y si la
camisa roja es un color de paleta de sprites o algo que viene de otra capa.
"""
from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import sprites_rom as SR   # noqa: E402

DATOS = Path(r'K:\Documents\Mesen2\LuaScriptData\Example')
PALBASE = 128
ZONA = (134, 174, 166, 216)


def main() -> None:
    oam, cgram, vram = SR.leer_datos()
    pan = Image.open(DATOS / 'pantalla30.png').convert('RGB')
    if pan.size != (256, 224):
        pan = pan.resize((256, 224), Image.NEAREST)
    pan = np.asarray(pan).astype(int)

    paletas = [[SR.color(cgram, PALBASE + p * 16 + k) for k in range(16)]
               for p in range(8)]

    donde = defaultdict(list)
    x0, y0, x1, y1 = ZONA
    for y in range(y0, y1):
        for x in range(x0, x1):
            c = tuple(int(v) for v in pan[y, x])
            donde[c].append((x, y))

    print(f'ZONA {ZONA}\n')
    print(f'{"color":>18} {"cuantos":>7}  {"donde esta (x,y)"}   '
          f'en que paleta esta')
    for c, pix in sorted(donde.items(), key=lambda kv: -len(kv[1])):
        xs = [p[0] for p in pix]
        ys = [p[1] for p in pix]
        en = []
        for p in range(8):
            if c in paletas[p]:
                k = paletas[p].index(c)
                en.append(f'pal{p}[{k}]')
        print(f'{str(c):>18} {len(pix):7d}  '
              f'x {min(xs)}-{max(xs)}  y {min(ys)}-{max(ys)}   '
              f'{", ".join(en) if en else "NINGUNA (no es de sprites)"}')

    print('\nleyenda de colores de los objetos que cubren la zona:')
    objs = SR.objetos(oam)
    ruta = DATOS / 'oam_f30.bin'
    if ruta.exists():
        objs = SR.objetos(ruta.read_bytes())
    for o in objs:
        if o['y'] >= 224:
            continue
        if o['x'] > 256 or not (x0 - 20 <= o['x'] <= x1 + 10):
            continue
        if not (y0 - 20 <= o['y'] <= y1 + 10):
            continue
        print(f'  obj{o["idx"]:3d}  ({o["x"]},{o["y"]})  tile {o["tile"]}  '
              f'pal {o["pal"]}  grande={o["grande"]}  '
              f'h={o["hflip"]} v={o["vflip"]}')


if __name__ == '__main__':
    main()
