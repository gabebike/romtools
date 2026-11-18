"""
buscar_torso.py - QUE TILE HAY DE VERDAD EN EL TORSO DEL JUGADOR LEJANO.

El puzzle que hay que resolver antes de dar por buena la decodificacion:

  * la OAM dice que el objeto 82 esta en la X = 48 (byte 328 = 48, y el bit
    alto de la X vale 0, o sea que no hay que sumarle nada)
  * su cabeza (obj81, X = 48) y su zapato (obj83, X = 48) calzan EXACTOS
    en la X = 48
  * pero el contenido de sus tiles (36, 37 arriba y 52, 53 abajo) calza un
    pixel mas a la izquierda: en la X = 47 acierta 57 pixeles de los 81 que
    no estan tapados, y en la X = 48 solo 10

O sea: o la X de la OAM no es 48 para este objeto, o el tile que hay en la
pantalla NO es el 36. Aqui se barre toda la VRAM para cada caja y se
imprime lo mejor, para ver si en (48,29) hay OTRO tile que calce mejor que
el 36 (en cuyo caso el problema es de tiles, no de posiciones).

Criterio: +1 acierto exacto, -3 pixel de fondo (color que no esta en ninguna
paleta de sprites), y se anotan aparte los pixels que caen sobre otro color
de sprite.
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
TOP = 3

# cajas del torso del jugador lejano: fila de arriba (y29-36) y fila de
# abajo (y37-44), probadas en la X que dice la OAM y una a la izquierda
CAJAS = [
    ('fila 0  x=48', 48, 29), ('fila 0  x=47', 47, 29),
    ('fila 1  x=48', 48, 37), ('fila 1  x=47', 47, 37),
    ('mitad dcha x=56', 56, 29), ('mitad dcha x=55', 55, 29),
    ('mitad dcha x=56 y37', 56, 37), ('mitad dcha x=55 y37', 55, 37),
]


def main() -> None:
    oam, cgram, vram = SR.leer_datos()
    ruta = DATOS / 'oam6_f8.bin'
    if ruta.exists():
        oam = ruta.read_bytes()

    pan = Image.open(DATOS / 'pantalla6_f8.png').convert('RGB')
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

    todos = []
    for addr in range(0, 65536, 32):
        px = SR.tile_4bpp(vram, addr)
        if px is None:
            continue
        pixeles = [(yy, xx, int(px[yy, xx]))
                   for yy in range(8) for xx in range(8)
                   if int(px[yy, xx]) != 0]
        if pixeles:
            todos.append((addr, pixeles))
    print(f'{len(todos)} tiles con contenido en la VRAM')

    for etiqueta, bx, by in CAJAS:
        caja = [[tuple(int(q) for q in pan[by + yy, bx + xx])
                 for xx in range(8)] for yy in range(8)]
        filas = []
        for addr, pixeles in todos:
            for p in range(8):
                pal = paletas[p]
                bien = malo = sf = 0
                for yy, xx, v in pixeles:
                    t = caja[yy][xx]
                    if tuple(pal[v]) == t:
                        bien += 1
                    elif t in fondo:
                        sf += 1
                    else:
                        malo += 1
                filas.append((bien, -sf, -malo, addr, p, sf, malo))
        filas.sort(reverse=True)
        print(f'{etiqueta}: caja ({bx},{by})')
        for bien, _, _, addr, p, sf, mo in filas[:TOP]:
            t = ((addr - 0x8000) // 32 if addr >= 0x8000 else -1)
            marca = ''
            if t in (36, 37, 52, 53):
                marca = '  <== es uno de los del objeto 82'
            print(f'    tile {t:5d} paleta {p}  acierta {bien:3d}  '
                  f'fondo {sf:3d}  otro color {mo:3d}{marca}')
        # y en concreto, los tiles que dice la OAM para el objeto 82
        esperados = (36, 37) if by == 29 else (52, 53)
        for delta, tt in enumerate(esperados):
            addr = 0x8000 + tt * 32
            res = [f for f in filas if f[3] == addr and f[4] == 1]
            if res:
                _, _, _, _, p, sf, mo = res[0]
                bien = res[0][0]
                print(f'    tile {tt:5d} paleta 1 (OAM)  acierta {bien:3d}  '
                      f'fondo {sf:3d}  otro color {mo:3d}')
            else:
                print(f'    tile {tt:5d} paleta 1 (OAM): VACIO')
        print()


if __name__ == '__main__':
    main()
