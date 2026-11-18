"""
inferir_paleta.py - CUAL ES LA PALETA REAL DE CADA OBJETO, SIN SUPONERLA.

El byte de atributos de la OAM tiene 8 bits para tres cosas (numero de tile,
paleta, prioridad, volteos) y NO se puede leer el registro que los define. Lo
que se ha usado hasta ahora ("paleta = bits 1-3") falla: el jugador de cerca
saldria con la paleta 4 (rojos y azules) y la pantalla pinta marrones, que
son de la paleta 0.

Este script no interpreta el byte: prueba los 8 tamanos posibles y las 8
paletas, y se queda con la combinacion cuyos pixeles coinciden con la
pantalla. La paleta que salga ES la paleta real del objeto (o al menos una
que explica lo que hay en pantalla), y con eso se puede cruzar con el byte
crudo para averiguar que bits son la paleta.

EL CRITERIO
===========
Para cada objeto, para cada tamano y para cada paleta, se pintan solo sus
pixeles opacos y se cuenta:
    bien  = el color de pantalla es exactamente el que pinto yo
    mal   = pinto algo donde la pantalla tiene fondo (sprite de mas)
Se premia bien con +1 y se penaliza mal con -3, igual que en
objeto_por_objeto.py.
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
OBJETOS = [8, 9, 16, 17, 18, 19, 20, 21, 22, 56, 57, 58, 59, 60,
           64, 65, 66, 80, 81, 82, 83, 84]
TAMANOS = [(8, 8), (16, 16), (8, 16), (16, 8), (16, 32), (32, 16), (32, 32)]


def pintar(o, cgram, vram, ancho, alto, pal, dx=0, dy=0):
    img = Image.new('RGBA', (256, 224), (0, 0, 0, 0))
    px = img.load()
    nx, ny = ancho // 8, alto // 8
    for fy in range(ny):
        for fx in range(nx):
            t = o['tile'] + fy * nx + fx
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
                    sx, sy = o['x'] + dx + lx, o['y'] + dy + ly
                    if not (0 <= sx < 256 and 0 <= sy < 224):
                        continue
                    c = SR.color(cgram, 128 + pal * 16 + v)
                    px[sx, sy] = (c[0], c[1], c[2], 255)
    a = np.asarray(img.convert('RGB')).astype(int)
    m = np.asarray(img.split()[-1]) > 0
    return a, m


def main() -> None:
    oam, cgram, vram = SR.leer_datos()
    ruta = DATOS / 'oam_f30.bin'
    if ruta.exists():
        oam = ruta.read_bytes()
    objs = SR.objetos(oam)

    pan = Image.open(DATOS / 'pantalla30.png').convert('RGB')
    if pan.size != (256, 224):
        pan = pan.resize((256, 224), Image.NEAREST)
    pan = np.asarray(pan).astype(int)

    paletas = [[SR.color(cgram, 128 + p * 16 + k) for k in range(16)]
               for p in range(8)]
    colores_sprite = {c for p in range(8) for c in paletas[p]}
    fondo = set()
    for y in range(224):
        for x in range(256):
            c = tuple(int(v) for v in pan[y, x])
            if c not in colores_sprite:
                fondo.add(c)

    print('obj  pal_oam   mejor_tam  mejor_pal  bien  mal   '
          'nota (lo que dice el byte de atributos)')
    for i in OBJETOS:
        o = objs[i]
        mejor = None
        for ancho, alto in TAMANOS:
            for pal in range(8):
                a, m = pintar(o, cgram, vram, ancho, alto, pal)
                if not m.any():
                    continue
                col = [tuple(int(v) for v in c) for c in pan[m]]
                bien = sum(1 for t in col if t in paletas[pal])
                mal = sum(1 for t in col if t in fondo)
                nota = bien - 3 * mal
                if mejor is None or nota > mejor[0]:
                    mejor = (nota, ancho, alto, pal, bien, mal)
        if mejor is None:
            print(f'{i:3d}  pal={o["pal"]}    NADA PINTA (tiles vacios)')
            continue
        _, ancho, alto, pal, bien, mal = mejor
        nota = ''
        if pal != o['pal']:
            nota = '  <== la paleta del byte NO es la que pinta'
        print(f'{i:3d}  pal={o["pal"]}      {ancho}x{alto:<5}    pal={pal}     '
              f'{bien:4d} {mal:4d}{nota}')


if __name__ == '__main__':
    main()
