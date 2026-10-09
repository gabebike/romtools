"""
emparejar_frames.py - LA PANTALLA Y LA OAM SON DEL MISMO FRAME?

Se midio que el objeto 82 (torso del jugador lejano) calza un pixel a la
izquierda de donde dice la OAM, mientras que TODOS los demas objetos calzan
exactamente en su sitio:

    obj81 (cabeza)  en x=48: 97 de 97 aciertos   en x=47: 44
    obj83 (zapato)  en x=48:  9 de  9 aciertos
    obj82 (torso)   en x=48: 28 aciertos         en x=47: 86   <== raro

La OAM es un volcado crudo de snesSpriteRam (544 bytes) y dice 48, y los
frames 6, 7 y 8 traen la MISMA OAM. Asi que no es un error de lectura: o el
hardware pinta a -1 (imposible: los demas objetos no se mueven), o LA
PANTALLA Y LA OAM NO SON DEL MISMO INSTANTE y solo se nota en los objetos
que se han movido entre un frame y el siguiente.

Para verlo se cruzan todas las pantallas con todas las OAM disponibles
(f1 a f8) y se ajusta cada pareja igual que ajuste_global.py. Si la pareja
correcta es (pantalla fN, OAM fN+1), la puntuacion lo delatara.

Se usa el tamano del bit de la OAM y se prueban las X candidatas, sin mas
vuelcos: lo que se compara es la pareja, no el ajuste.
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
PANTALLAS = [1, 4, 5, 8]
OAMS = list(range(1, 9))
Estricto = '--estricto' in sys.argv


def posibles_x(x):
    # con --estricto no se permite NINGUN desplazamiento: solo la X de la
    # OAM (y las lecturas de 9 bits para las que estan fuera de pantalla).
    # Asi la puntuacion de cada pareja pantalla/OAM depende solo de que
    # sean del mismo instante.
    if Estricto:
        return [x - 512] if x >= 256 else [x]
    base = [x - 512, x - 256, x] if x >= 256 else [x]
    for e in (x - 1, x + 1, x - 2, x + 2):
        if e not in base and -8 <= e < 256:
            base.append(e)
    return sorted(set(base), key=lambda v: abs(v - x))


def pintar(o, cgram, vram, tam, xoff):
    if tam is None:
        return None
    ancho, alto = tam
    img = Image.new('RGBA', (256, 224), (0, 0, 0, 0))
    px = img.load()
    for fy in range(alto // 8):
        for fx in range(ancho // 8):
            t = o['tile'] + fy * 16 + fx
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
                    sx, sy = o['x'] + xoff + lx, o['y'] + ly
                    if not (0 <= sx < 256 and 0 <= sy < 224):
                        continue
                    c = SR.color(cgram, 128 + o['pal'] * 16 + v)
                    px[sx, sy] = (c[0], c[1], c[2], 255)
    a = np.asarray(img.convert('RGB')).astype(int)
    m = np.asarray(img.split()[-1]) > 0
    if not m.any():
        return None
    return a, m


def puntuar(capas, fondo_bool):
    pintado = np.zeros((224, 256), dtype=bool)
    bien = np.zeros((224, 256), dtype=bool)
    mal = np.zeros((224, 256), dtype=bool)
    for c in reversed(capas):
        m, ok, malo = c['m'], c['ok'], c['malo']
        sel = m & ~pintado
        bien |= ok & sel
        mal |= malo & sel
        pintado |= m
    return (int(bien.sum()) - 3 * int(mal.sum()),
            int(bien.sum()), int(mal.sum()), int(pintado.sum()))


def main() -> None:
    oam0, cgram, vram = SR.leer_datos()
    oams = {}
    for n in OAMS:
        p = DATOS / f'oam6_f{n}.bin'
        if p.exists():
            oams[n] = p.read_bytes()

    pantallas = {}
    for n in PANTALLAS:
        p = DATOS / f'pantalla6_f{n}.png'
        if not p.exists():
            continue
        im = Image.open(p).convert('RGB')
        if im.size != (256, 224):
            im = im.resize((256, 224), Image.NEAREST)
        pantallas[n] = np.asarray(im).astype(int)

    paletas = [[SR.color(cgram, 128 + p * 16 + k) for k in range(16)]
               for p in range(8)]
    colores_sprite = {c for p in range(8) for c in paletas[p]}

    cache = {}
    print(f'{"pantalla":>9} {"oam":>5} {"puntos":>7} {"bien":>5} {"mal":>4} '
          f'{"pintados":>8}   cambio de estado')
    for np_ in PANTALLAS:
        if np_ not in pantallas:
            continue
        pan = pantallas[np_]
        fondo_bool = np.zeros((224, 256), dtype=bool)
        for y in range(224):
            for x in range(256):
                if tuple(int(v) for v in pan[y, x]) not in colores_sprite:
                    fondo_bool[y, x] = True

        for no in OAMS:
            if no not in oams:
                continue
            objs = SR.objetos(oams[no])
            vivos = [o for o in objs
                     if (o['x'] or o['y'] or o['attr']) and o['y'] < 224]

            tams = {o['idx']: (16, 16) if o['grande'] else (8, 8)
                    for o in vivos}
            xs = {o['idx']: 0 for o in vivos}
            ccache = {}

            def capa(i, tam, xoff):
                key = (i, tam, xoff)
                if key not in ccache:
                    r = pintar(objs[i], cgram, vram, tam, xoff)
                    if r is None:
                        ccache[key] = None
                    else:
                        a, m = r
                        ig = (np.abs(a - pan).sum(axis=2) == 0)
                        ccache[key] = {'m': m, 'ok': m & ig,
                                       'malo': m & ~ig & fondo_bool}
                return ccache[key]

            def todo():
                return [c for c in (capa(o['idx'], tams[o['idx']],
                                          xs[o['idx']]) for o in vivos)
                        if c is not None]

            mejor = puntuar(todo(), fondo_bool)
            for _ in range(2):
                cambia = False
                for o in vivos:
                    i = o['idx']
                    orig = (tams[i], xs[i])
                    mt, mx = orig
                    for tam in ((16, 16) if o['grande'] else (8, 8), None):
                        for xo in posibles_x(o['x']):
                            dx = xo - o['x']
                            if (tam, dx) == (mt, mx):
                                continue
                            tams[i], xs[i] = tam, dx
                            t, b, m, p_ = puntuar(todo(), fondo_bool)
                            if t > mejor[0]:
                                mejor = (t, b, m, p_)
                                mt, mx = tam, dx
                                cambia = True
                    tams[i], xs[i] = mt, mx
                if not cambia:
                    break

            marca = ''
            if np_ == no:
                marca = '   <== pareja natural'
            print(f'{np_:>9} {no:>5} {mejor[0]:>7} {mejor[1]:>5} {mejor[2]:>4} '
                  f'{mejor[3]:>8}{marca}')
        print()


if __name__ == '__main__':
    main()
