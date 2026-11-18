"""
buscar_piernas.py - QUE TILE PINTA LAS PIERNAS, BUSCADO SIN CASTIGAR EL FONDO.

Con la regla nueva (fila de abajo = tile + 16) la cabeza, el torso, la
camisa y la raqueta salen calzando pixel a pixel, pero las PIERGNAS de los
dos jugadores siguen sin salir: al probar con buscar_tile.py la caja de las
piernas no encuentra ningun tile que valga nada.

Antes de darlo por perdido hay que mirar mejor el resultado, porque el
criterio de antes castigaba con -3 cada pixel de fondo y una caja de piernas
es MAYORIA de fondo (entre las dos piernas y alrededores). Aqui se ordena
solo por aciertos, y de cada candidato se imprime: cuantos aciertan, cuantos
caen sobre fondo y cuantos sobre otro color de sprite. Un tile bueno tiene
muchos aciertos, pocos sobre fondo y casi ningun otro color.

Se prueban tambien las dos reglas de fila (tile+2 y tile+16) para poder
compararlas con las mismas cartas.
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
TOP = 5

# las cajas donde faltan piernas y zapatos
CAJAS = [
    (48, 37), (56, 37),        # piernas del jugador lejano
    (48, 41), (56, 41),        # zapatos del lejano
    (145, 205), (153, 205),    # piernas del cercano
    (144, 191), (152, 191),    # pelota
]

# que tiles cabria esperar en cada caja, y con que paleta
CANDIDATOS = {
    (48, 37): [('fila 1 = +2', 36, 1, 2),
               ('fila 1 = +16', 36, 1, 16),
               ('obj81 fila 3', 32, 0, 48),
               ('obj81 fila 2', 32, 0, 32)],
    (56, 37): [('fila 1 = +2', 36, 1, 3),
               ('fila 1 = +16', 36, 1, 17),
               ('obj81 fila 3', 32, 0, 49),
               ('obj81 fila 2', 32, 0, 33)],
    (48, 41): [('obj83 8x8', 132, 4, 0),
               ('obj82 fila 1', 36, 1, 16),
               ('obj81 fila 3', 32, 0, 48)],
    (56, 41): [('obj84 8x8', 133, 4, 0),
               ('obj82 fila 1', 36, 1, 17),
               ('obj81 fila 3', 32, 0, 49)],
    (145, 205): [('obj16 fila 1 = +2', 10, 4, 2),
                 ('obj16 fila 1 = +16', 10, 4, 16),
                 ('obj18 fila 1 = +2', 2, 4, 2),
                 ('obj18 fila 1 = +16', 2, 4, 16)],
    (153, 205): [('obj16 fila 1 = +2', 10, 4, 3),
                 ('obj16 fila 1 = +16', 10, 4, 17),
                 ('obj18 fila 1 = +16', 2, 4, 17)],
    (144, 191): [('obj8 8x8', 130, 4, 0),
                 ('obj19 fila 1 = +16', 4, 5, 16)],
    (152, 191): [('obj9 o obj8', 130, 4, 0),
                 ('obj19 fila 1 = +16', 4, 5, 17)],
}


def main() -> None:
    oam, cgram, vram = SR.leer_datos()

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

    for bx, by in CAJAS:
        caja = [[tuple(int(q) for q in pan[by + yy, bx + xx])
                 for xx in range(8)] for yy in range(8)]
        filas = []
        for addr, pixeles in todos:
            for p in range(8):
                pal = paletas[p]
                bien = malo = sobre_fondo = 0
                for yy, xx, v in pixeles:
                    t = caja[yy][xx]
                    if tuple(pal[v]) == t:
                        bien += 1
                    elif t in fondo:
                        sobre_fondo += 1
                    else:
                        malo += 1
                filas.append((bien, -sobre_fondo, -malo, addr, p,
                              sobre_fondo, malo))
        filas.sort(reverse=True)
        print(f'caja ({bx},{by}):')
        for bien, _, _, addr, p, sf, mo in filas[:TOP]:
            t = (addr - 0x8000) // 32 if addr >= 0x8000 else -1
            nota = ''
            if bien >= 16 and sf <= 4 and mo <= 6:
                nota = '   <== parece bueno'
            print(f'    tile {t:4d} paleta {p}  acierta {bien:2d}  '
                  f'fondo {sf:2d}  otro color {mo:2d}{nota}')
        # y ahora, a mano, las dos reglas de fila para este objeto
        print('    lo que dirian las reglas (paleta del objeto):')
        for etiqueta, base, pal, desplaz in CANDIDATOS.get((bx, by), []):
            for delta in (0, 1):
                tt = base + desplaz + delta
                addr = 0x8000 + tt * 32
                res = [f for f in filas if f[3] == addr and f[4] == pal]
                if res:
                    bien, _, _, _, _, sf, mo = res[0]
                    print(f'      {etiqueta:12} tile {tt:4d}  acierta '
                          f'{bien:2d}  fondo {sf:2d}  otro {mo:2d}')
                else:
                    print(f'      {etiqueta:12} tile {tt:4d}  VACIO')
        print()


if __name__ == '__main__':
    main()
