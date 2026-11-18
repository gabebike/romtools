"""
paletas_personaje.py - QUE NUMERO DE PALETA ES LA PIEL, LA CAMISETA Y EL PELO.

El original NO tiene 20 sprites: tiene UN sprite y 20 paletas. Asi que para
que cada personaje se vea con sus colores hay que saber que indice de paleta
significa que cosa. Aqui se imprime el personaje dibujado con un caracter por
INDICE DE PALETA (no por color), y debajo la leyenda con el color RGB de cada
uno y cuantos pixeles ocupa, para poder asignarlo a mano: la cara y las
piernas es piel, el torso es camiseta, la parte de arriba de la cabeza es
pelo.

El numero que se guarda es pal*16+indice, que es lo que va en el PNG de
indices (`*_idx.png`) y lo que Godot usa para recolorear.

Uso:  python paletas_personaje.py [frame]   -> por omision, frame 1
"""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import sprites_rom as SR   # noqa: E402

DATOS = Path(r'R:\Documents\Mesen2\LuaScriptData\Example')
PALBASE = 128
GRUPOS = {
    'jugador_cerca': [16, 17, 18, 19, 20, 21, 22],
    'jugador_lejos': [80, 81, 82, 83, 84],
}
DIGITOS = '0123456789abcdefghijklmnopqrstuvwxyz'


def pintar_idx(o, cgram, vram):
    """(indice pal*16+i, mascara) del objeto, ya en su sitio."""
    ancho, alto = (16, 16) if o['grande'] else (8, 8)
    idx = np.zeros((224, 256), dtype=np.int32)
    m = np.zeros((224, 256), dtype=bool)
    ox = o['x'] - 512 if o['x'] >= 256 else o['x']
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
                    sx, sy = ox + lx, o['y'] + ly
                    if 0 <= sx < 256 and 0 <= sy < 224:
                        idx[sy, sx] = PALBASE + o['pal'] * 16 + v
                        m[sy, sx] = True
    return idx, m


def main() -> None:
    n = sys.argv[1] if len(sys.argv) > 1 else '1'
    oam, cgram, vram = SR.leer_datos()
    ruta = DATOS / f'oam6_f{n}.bin'
    if ruta.exists():
        oam = ruta.read_bytes()
    objs = SR.objetos(oam)

    for nombre, indices in GRUPOS.items():
        idx = np.zeros((224, 256), dtype=np.int32)
        m = np.zeros((224, 256), dtype=bool)
        for i in indices:
            o = objs[i]
            if o['y'] >= 224:
                continue
            a, b = pintar_idx(o, cgram, vram)
            sel = b & ~m          # el indice menor de la OAM queda encima
            idx[sel] = a[sel]
            m |= b

        ys, xs = np.nonzero(m)
        y0, y1, x0, x1 = int(ys.min()), int(ys.max()), int(xs.min()), int(xs.max())
        print(f'\n===== {nombre}  (x{x0}-{x1} y{y0}-{y1}) =====')
        print('    ' + ''.join(str((x0 + k) % 10) for k in range(x1 - x0 + 1)))
        cuenta = Counter()
        for y in range(y0, y1 + 1):
            fila = ''
            for x in range(x0, x1 + 1):
                if not m[y, x]:
                    fila += '.'
                else:
                    v = int(idx[y, x]) - PALBASE
                    # 36 caracteres: con el modulo no puede haber dos indices
                    # distintos con el mismo simbolo si el rango usado mide
                    # 36 o menos (en el jugador lejos van del 1 al 31 y en el
                    # cercano del 65 al 95, que son 31 numeros)
                    fila += DIGITOS[v % 36]
                    cuenta[v] += 1
            print(f'{y:3d} {fila}')

        print('  leyenda (n = pal*16+indice):')
        for v, n_px in sorted(cuenta.items(), key=lambda kv: -kv[1]):
            c = SR.color(cgram, PALBASE + v)
            print(f'    {DIGITOS[v % 36]}  n={v:3d}  pal{v // 16}[{v % 16}]  '
                  f'RGB {tuple(int(x) for x in c)}  {n_px} px')


if __name__ == '__main__':
    main()
