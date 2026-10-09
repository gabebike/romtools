"""
tiles_ascii.py - LOS TILES DE LOS SPRITES IMPRESOS COMO TEXTO.

Para ver si los tiles 0..9 (que son los que usa el jugador de cerca) estan
todos rellenos o hay algunos vacios, y si el orden de los tiles dentro de un
sprite de 16x16 es por filas o por columnas. Cada tile sale como 8 lineas de
8 caracteres, con el valor 0-15 en hexadecimal.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import sprites_rom as SR   # noqa: E402

TILES = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 32, 33, 34, 35, 36, 37, 38, 39,
         40, 41, 42, 43, 130, 131, 132, 133, 134, 135]


def main() -> None:
    oam, cgram, vram = SR.leer_datos()
    for t in TILES:
        a = SR.addr_tile(t)
        px = SR.tile_4bpp(vram, a)
        relleno = int((px > 0).sum()) if px is not None else -1
        print(f'tile {t:4d}  addr 0x{a:04X}  pixeles distintos de 0: '
              f'{relleno:2d}/64')
        if px is None:
            continue
        for fila in px:
            print('        ' + ''.join(format(int(v), 'X') for v in fila))
        print()


if __name__ == '__main__':
    main()
