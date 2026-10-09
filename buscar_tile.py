"""
buscar_tile.py - EN QUE DIRECCION DE LA VRAM ESTA UN TILE QUE SI ENCAJA.

La OAM del jugador de cerca dice tiles 0, 2, 4 y 6, y en la VRAM volcada el
0 y el 1 tienen la cabeza, pero el 2, el 3, el 4 y el 5 estan VACIOS: con eso
no sale ni la cara ni los brazos ni las piernas, y en pantalla estan.

Antes de concluir nada hay que responder una pregunta concreta: ¿estan esos
pixeles en ALGUNA otra parte del volcado de VRAM? Aqui se barre entera (de
0x0000 a 0xFFFF de 32 en 32) y para cada trozo de pantalla se imprime el
tile y la paleta que mas encajan. Si sale una direccion que no es la que
dice la formula, la formula esta mal; si no sale NADA, el volcado es de otro
momento que la pantalla y hay que volver a volcarlo todo en la misma pasada.

EL CRITERIO
===========
Para cada caja de 8x8 de la pantalla y para cada tile de la VRAM y cada una
de las 8 paletas de sprites: +1 si un pixel opaco coincide con el color de
pantalla, -3 si un pixel opaco cae sobre fondo. Se imprime lo mejor.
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

# cajas de 8x8 a buscar: la esquina de cada fila de cada objeto, con el tile
# que diria la regla de siempre (t, t+1 en la fila 0) y la regla nueva
# (t+16, t+17 en la fila 1)
CAJAS = [
    ((139, 177), 0), ((147, 177), 1),        # obj17 fila 0
    ((139, 185), 16), ((147, 185), 17),      # obj17 fila 1
    ((141, 179), 4), ((149, 179), 5),        # obj19 fila 0
    ((141, 187), 20), ((149, 187), 21),      # obj19 fila 1
    ((141, 195), 6), ((149, 195), 7),        # obj20 fila 0
    ((141, 203), 22), ((149, 203), 23),      # obj20 fila 1
    ((139, 193), 2), ((147, 193), 3),        # obj18 fila 0
    ((139, 201), 18), ((147, 201), 19),      # obj18 fila 1
    ((145, 197), 10), ((153, 197), 11),      # obj16 fila 0
    ((145, 205), 26), ((153, 205), 27),      # obj16 fila 1
    ((48, 17), 32), ((56, 17), 33),          # obj81 (lejos) fila 0
    ((48, 25), 48), ((56, 25), 49),          # obj81 fila 1
    ((48, 29), 36), ((56, 29), 37),          # obj82 fila 0
    ((48, 37), 52), ((56, 37), 53),          # obj82 fila 1
    ((54, 26), 42), ((62, 26), 43),          # obj80 (raqueta) fila 0
    ((54, 34), 58), ((62, 34), 59),          # obj80 fila 1
    ((48, 41), 132), ((56, 41), 133),        # obj83, obj84 (8x8)
]
MINIMO = -1000000    # imprime lo mejor de cada caja aunque no llegue al umbral


def tiles_de_vram(vram: np.ndarray):
    """Todos los trozos de 32 bytes de la VRAM, ya decodificados, y solo con
    los pixeles distintos de 0 (que son los unicos que pintan)."""
    out = []
    for addr in range(0, 65536, 32):
        px = SR.tile_4bpp(vram, addr)
        if px is None:
            out.append((addr, []))
            continue
        pixeles = [(yy, xx, int(px[yy, xx]))
                   for yy in range(8) for xx in range(8)
                   if int(px[yy, xx]) != 0]
        out.append((addr, pixeles))
    return out


def main() -> None:
    oam, cgram, vram = SR.leer_datos()
    pan = Image.open(DATOS / 'pantalla30.png').convert('RGB')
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

    todos = tiles_de_vram(vram)
    x0, y0 = 0, 0
    print(f'buscando en toda la VRAM, umbral {MINIMO}/64\n')
    for (bx, by), esperado in CAJAS:
        caja = [[tuple(int(q) for q in pan[by + yy, bx + xx])
                 for xx in range(8)] for yy in range(8)]
        mejores = []
        for addr, pixeles in todos:
            if not pixeles:
                continue
            for p in range(8):
                pal = paletas[p]
                bien = mal = 0
                for yy, xx, v in pixeles:
                    t = caja[yy][xx]
                    if tuple(pal[v]) == t:
                        bien += 1
                    elif t in fondo:
                        mal += 1
                sc = bien - 3 * mal
                if sc >= MINIMO:
                    mejores.append((sc, addr, p, bien, mal))
        if not mejores:
            print(f'caja ({bx},{by})  NADA en toda la VRAM')
            continue
        mejores.sort(reverse=True)
        addr_esp = 0x8000 + esperado * 32
        esp = [m for m in mejores if m[1] == addr_esp]
        sc, addr, p, bien, mal = mejores[0]
        marca = 'ENCAJA' if addr == addr_esp else 'otra cosa'
        print(f'caja ({bx},{by})  mejor: tile {(addr - 0x8000) // 32:4d} '
              f'paleta {p}  puntos {sc}  bien {bien} mal {mal}   [{marca}]')
        if esp:
            sc2, _, p2, b2, m2 = esp[0]
            print(f'                 tile esperado {esperado:4d} -> '
                  f'paleta {p2}  puntos {sc2}  bien {b2} mal {m2}')
        else:
            print(f'                 tile esperado {esperado:4d} -> '
                  f'VACIO o fuera de rango')


if __name__ == '__main__':
    main()
