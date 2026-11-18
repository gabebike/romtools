"""
alinear_objeto.py - ESTA EL OBJETO DONDE DICE LA OAM? BUSCANDO EL DESPLAZAMIENTO.

Con la regla de fila nueva (+16) la mayoria de los objetos calzan, pero al
mirar el jugador lejano a mano las piernas no cuadran y hasta el torso se
desplaza: la caja (48,29) con los tiles 36 y 37 no reproduce la fila 29 de
la pantalla.

Antes de tocar la regla de fila hay que responder otra pregunta mas basica:
Y SI LA POSX DE LA OAM NO ES LA QUE PINTA? Aqui se pinta cada objeto SUETO
en su sitio y se recorre en cruz (dx, dy de -8 a +8) contando aciertos. Si
el mejor desplazamiento no es (0,0) el objeto esta donde no dice la OAM, y
en cambio si (0,0) es lo mejor y aun asi faltan pixeles, lo que falla es el
contenido de los tiles.

El criterio: +1 si el pixel pintado coincide exacto con la pantalla, -3 si
cae sobre fondo (color que no esta en ninguna paleta de sprites), 0 si cae
sobre otro color de sprite (que puede ser otro objeto encima).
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
ALCANCE = 8

# tamano por objeto (lo que dejo ajuste_global.py, con la regla +16)
TAMS = {
    8: (8, 8), 9: (8, 8), 16: (16, 16), 17: (16, 16), 18: (16, 16),
    19: (16, 16), 20: (16, 16), 21: (8, 8), 22: (8, 8),
    56: (16, 16), 57: (16, 16), 58: (16, 16), 59: (16, 16), 60: (16, 16),
    64: (16, 16), 65: (16, 16), 66: (16, 16),
    80: (16, 16), 81: (16, 16), 82: (16, 16), 83: (8, 8), 84: (8, 8),
}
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
    # se puede elegir frame: python alinear_objeto.py 1   -> pantalla6_f1 +
    # oam6_f1.  Sirve para responder a la duda del objeto 82: si el -1 sale
    # SOLO en el frame 8 y en el 1 calza en su sitio, el -1 es un cambio de
    # animacion entre los dos frames (y la VRAM volcada esta de un frame
    # anterior); si sale en los dos, es algo sistematico de la decodificacion.
    n = sys.argv[1] if len(sys.argv) > 1 else '8'
    oam, cgram, vram = SR.leer_datos()
    ruta = DATOS / f'oam6_f{n}.bin'
    if ruta.exists():
        oam = ruta.read_bytes()
    objs = SR.objetos(oam)

    pan = Image.open(DATOS / f'pantalla6_f{n}.png').convert('RGB')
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

    print(f'=== pantalla6_f{n}.png + oam6_f{n}.bin ===')
    for o in objs:
        i = o['idx']
        if i not in TAMS:
            continue
        tam = TAMS[i]
        x0 = o['x'] + XOFF.get(i, 0)
        y0 = o['y']
        a, m = pintar(o, cgram, vram, tam, x0, y0)
        if not m.any():
            print(f'obj{i:3d} ({x0},{y0}) {tam}: NO PINTA (tiles vacios)')
            continue
        res = []
        for dy in range(-ALCANCE, ALCANCE + 1):
            for dx in range(-ALCANCE, ALCANCE + 1):
                # se mueve el objeto ENTERO y se vuelve a comparar con la
                # pantalla, que no se toca (si se movieran los dos a la vez
                # el resultado seria el mismo de siempre)
                as_ = np.roll(np.roll(a, dy, axis=0), dx, axis=1)
                sm = np.roll(np.roll(m, dy, axis=0), dx, axis=1)
                sm[0] = False
                sm[-1] = False
                sm[:, 0] = False
                sm[:, -1] = False
                sg = (np.abs(as_ - pan).sum(axis=2) == 0) & sm
                bien = int(sg.sum())
                mal = int((sm & fondo_bool & ~sg).sum())
                res.append((bien - 3 * mal, dx, dy, bien, mal))
        res.sort(key=lambda r: (r[0], -abs(r[1]) - abs(r[2])), reverse=True)
        sc0 = [r for r in res if r[1] == 0 and r[2] == 0][0]
        sc, dx, dy, b1, m1 = res[0]
        marca = '' if (dx, dy) == (0, 0) else f'  <== MOVER {dx:+d},{dy:+d}'

        # la fila de -2 a +2 con dy=0, para ver si PREFIERE moverse o si el
        # mejor desplazamiento es un empate (si hay empate, el orden pone
        # primero el (0,0), asi que un (0,0) empatado no es nada raro)
        fila = []
        for d in range(-2, 3):
            e = [r for r in res if r[1] == d and r[2] == 0][0]
            fila.append(f'{d:+d}:{e[3]:3d}/{e[4]:2d}')
        print(f'obj{i:3d} pal{o["pal"]} tile{o["tile"]:4d} '
              f'({x0:4d},{y0:3d}) {tam[0]}x{tam[1]}: '
              f'{"  ".join(fila)}   mejor ({dx:+d},{dy:+d}) '
              f'puntos {sc:4d}{marca}')


if __name__ == '__main__':
    main()
