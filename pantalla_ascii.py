"""
pantalla_ascii.py - LA PANTALLA EN TEXTO, CON EL INDICE DE PALETA DE CADA PIXEL.

Para saber QUE dibuja la SNES de verdad en una zona (sin adivinar nada), se
imprime cada pixel con el indice 0-15 de la paleta de sprites en la que cae
su color, o '.' si es un color que no esta en ninguna paleta de sprites (fondo
u otra capa). Asi se ve la silueta real del personaje y con que colores esta
hecha, y a partir de ahi se puede decir que tile y que objeto la pinta.

Ademas se imprime, para la misma zona, el mismo mapa con lo que decodifica la
OAM, para comparar estructura.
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
ZONA = (134, 174, 162, 216)


def mapa(arr, paletas, titulo):
    x0, y0, x1, y1 = ZONA
    print(f'\n{titulo}')
    print(f'{"":6s}' + ''.join(str((x // 10) % 10) for x in range(x0, x1)))
    print(f'{"":6s}' + ''.join(str(x % 10) for x in range(x0, x1)))
    for y in range(y0, y1):
        linea = []
        for x in range(x0, x1):
            c = tuple(int(v) for v in arr[y, x])
            car = '.'
            for p in range(8):
                if c in paletas[p]:
                    k = paletas[p].index(c)
                    car = '0123456789abcdef'[k]
                    break
            linea.append(car)
        print(f'{y:5d}  ' + ''.join(linea))


def main() -> None:
    oam, cgram, vram = SR.leer_datos()
    ruta = DATOS / 'oam_f30.bin'
    if ruta.exists():
        oam = ruta.read_bytes()
    objs = SR.objetos(oam)
    paletas = [[SR.color(cgram, PALBASE + p * 16 + k) for k in range(16)]
               for p in range(8)]

    pan = Image.open(DATOS / 'pantalla30.png').convert('RGB')
    if pan.size != (256, 224):
        pan = pan.resize((256, 224), Image.NEAREST)
    pan = np.asarray(pan).astype(int)
    mapa(pan, paletas, 'LA PANTALLA REAL (letra = indice de paleta, '
                       '. = no es de ninguna paleta de sprites)')

    print('\nLEYENDA DE PALETAS')
    for p in range(8):
        print(f'  paleta {p}: ' + ' '.join(
            f'{"0123456789abcdef"[k]}={c}' for k, c in enumerate(paletas[p])))


if __name__ == '__main__':
    main()
