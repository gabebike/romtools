"""
sprites_rom.py - LEER LO QUE SE HA VOLCADO DEL EMULADOR Y VER LOS SPRITES.

De la sonda sprites3.lua (que corre en Mesen2) se tienen tres ficheros en
K:\\Documents\\Mesen2\\LuaScriptData\\Example:

    oam.bin        544 bytes   las 128 posiciones + la tabla alta de 32 bytes
    cgram512.bin   512 bytes   los 256 colores del SNES (128-255 = sprites)
    vram64k.bin   65536 bytes  la VRAM entera, con todos los tiles

Este script:
  1. lista los objetos de la OAM, con su posicion, su tile y su paleta
  2. decodifica tiles de 4bpp de la VRAM con varias hipotesis de direccion
     base, para ver con cual salen graficos con sentido
  3. pinta los objetos encima de un lienzo y guarda la imagen

LA DIRECCION BASE DEL $2101
===========================
La OAM guarda un numero de tile de 9 bits (8 bits + el bit 0 del atributo).
Para convertirlo en una direccion de la VRAM hacen falta dos campos del
registro $2101, que no se pueden leer, pero si estan en el estado:

    ppu.oamBaseAddress   = 16384
    ppu.oamAddressOffset = 4096

La formula de la SNES es (en palabras de 16 bits):

    addr = base * 0x1000 + (tile & 0xFF) * 16
           + (tile >> 8) * (0x1000 + gap * 0x400)

y aqui se prueban las dos interpretaciones (palabras o bytes) de esos dos
campos, porque no esta escrito a mano cual de las dos usa Mesen.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

AQUI = Path(__file__).resolve().parent
DATOS = Path(r'K:\Documents\Mesen2\LuaScriptData\Example')
SALIDA = AQUI / 'salida'


def leer_datos():
    oam = (DATOS / 'oam.bin').read_bytes()
    cgram = (DATOS / 'cgram512.bin').read_bytes()
    vram = (DATOS / 'vram64k.bin').read_bytes()
    return oam, cgram, vram


def color(cgram: bytes, i: int) -> tuple[int, int, int]:
    w = cgram[i * 2] | (cgram[i * 2 + 1] << 8)
    r, g, b = w & 31, (w >> 5) & 31, (w >> 10) & 31
    return ((r << 3) | (r >> 2), (g << 3) | (g >> 2), (b << 3) | (b >> 2))


def objetos(oam: bytes):
    """Los 128 objetos, con la tabla alta ya aplicada."""
    out = []
    for i in range(128):
        x, y, tile, attr = oam[i * 4:i * 4 + 4]
        alto = oam[512 + i // 4]
        x |= ((alto >> ((i % 4) * 2)) & 1) << 8
        grande = (alto >> ((i % 4) * 2 + 1)) & 1
        out.append(dict(
            idx=i, x=x, y=y, tile=tile | ((attr & 1) << 8),
            pal=(attr >> 1) & 7, pri=(attr >> 4) & 3,
            hflip=(attr >> 6) & 1, vflip=(attr >> 7) & 1,
            grande=grande, attr=attr, yb=alto))
    return out


def tile_4bpp(vram: bytes, addr: int) -> np.ndarray:
    """Un tile de 8x8 y 4bpp (32 bytes) como indices 0-15."""
    if addr < 0 or addr + 32 > len(vram):
        return None
    d = vram[addr:addr + 32]
    px = np.zeros((8, 8), dtype=np.uint8)
    for fila in range(8):
        b0, b1, b2, b3 = d[fila * 2], d[fila * 2 + 1], \
            d[fila * 2 + 16], d[fila * 2 + 17]
        for c in range(8):
            bit = 7 - c
            v = ((b0 >> bit) & 1) | (((b1 >> bit) & 1) << 1) | \
                (((b2 >> bit) & 1) << 2) | (((b3 >> bit) & 1) << 3)
            px[fila, c] = v
    return px


def direccion_tile(tile: int, base: int, gap: int, unidad: str) -> int:
    """La direccion en bytes de un tile de 4bpp, en la hipotesis dada."""
    if unidad == 'palabra':
        a = base * 0x1000 + (tile & 0xFF) * 16 + \
            (tile >> 8) * (0x1000 + gap * 0x400)
        return a * 2
    a = base * 0x2000 + (tile & 0xFF) * 32 + \
        (tile >> 8) * (0x2000 + gap * 0x800)
    return a


def main():
    oam, cgram, vram = leer_datos()
    print(f'oam {len(oam)}  cgram {len(cgram)}  vram {len(vram)}')
    objs = objetos(oam)
    usados = [o for o in objs if o['tile'] or o['pal'] or (o['yb'] & 0xFC)]
    print(f'\n=== {len(usados)} objetos con algo escrito ===')
    print(f'{"i":>4}{"x":>5}{"y":>5}{"tile":>6}{"pal":>4}{"pri":>4}'
          f'{"grande":>7}{"h":>3}{"v":>3}')
    for o in usados[:70]:
        print(f'{o["idx"]:>4}{o["x"]:>5}{o["y"]:>5}{o["tile"]:>6}{o["pal"]:>4}'
              f'{o["pri"]:>4}{o["grande"]:>7}{o["hflip"]:>3}{o["vflip"]:>3}')
    if len(usados) > 70:
        print(f'  ... y {len(usados) - 70} mas')

    print('\n=== las paletas de los sprites (CGRAM 128-255) ===')
    for p in range(8):
        cols = [color(cgram, 128 + p * 16 + k) for k in range(16)]
        print(f'  sprite paleta {p}: {cols}')

    # que tamanos de tile se usan
    tiles = sorted({o['tile'] for o in usados})
    print(f'\n=== {len(tiles)} tiles distintos ===')
    print(f'  min {min(tiles)}  max {max(tiles)}')
    print(f'  {tiles[:40]}')

    # que hipotesis de direccion da graficos con sentido
    print('\n=== que hipotesis de direccion da graficos con sentido ===')
    base = 16384
    gap = 4096
    pruebas = [
        ('palabra', base, gap),
        ('palabra', base // 0x1000, gap // 0x400),
        ('byte', base, gap),
        ('byte', base // 0x1000, gap // 0x400),
        ('palabra', base // 2, gap),
        ('byte', base // 2, gap),
    ]
    # un tile "con sentido" tiene colores distintos de 0 y no es todo relleno
    for uni, b, g in pruebas:
        vistos = set()
        buenos = 0
        for t in tiles:
            a = direccion_tile(t, b, g, uni)
            px = tile_4bpp(vram, a)
            if px is None:
                continue
            vistos.add(len(np.unique(px)))
            if 1 < len(np.unique(px)) <= 8:
                buenos += 1
        print(f'  {uni:8s} base={b:<7} gap={g:<6} -> tiles usables '
              f'{buenos}/{len(tiles)}  colores distintos {sorted(vistos)}')

    pintar(objs, cgram, vram, '8x8', 'todo8')
    pintar(objs, cgram, vram, '16x16', 16)
    pintar(objs, cgram, vram, '8x16', 'alto')
    pintar(objs, cgram, vram, '32x32', 32)
    pintar(objs, cgram, vram, '16x32', 16)
    print('\n  -> salida/sprites_8x8.png, _16x16.png, _8x16.png, _32x32.png')


BASE_BUENA = 0x8000       # byte 32768 de la VRAM: la base de los sprites
GAP_BUENO = 0x4000        # salto entre el bloque bajo (tiles 0-255) y el alto


def addr_tile(tile: int) -> int:
    return BASE_BUENA + (tile & 0xFF) * 32 + (tile >> 8) * GAP_BUENO


FILA_ENTRE_FILAS = 16   # cuantos tiles salta la fila de abajo de un sprite


def _tiles_de(lado_x: int, lado_y: int, tile: int):
    """Los indices de tile que ocupa un objeto de lado_x por lado_y.

    En la SNES un sprite grande esta hecho de tiles de 8x8, y aqui NO se
    supone como se numeran: buscar_tile.py comparo caja por caja con la
    pantalla y el resultado es que la fila de abajo NO esta a +2 tiles sino
    a +16. Los seis objetos del turno de saque lo confirman:

        obj17 (tile 0)  arriba 0,1   abajo 16,17
        obj19 (tile 4)            4,5        20,21
        obj20 (tile 6)            6,7        22,23
        obj81 (tile 32)          32,33       48,49
        obj82 (tile 36)          36,37       52,53
        obj80 (tile 42)          42,43       58,59

    y en todos los casos las casillas calzan con la pantalla. Con la regla
    de +2, los tiles 2, 3, 4 y 5 quedarian vacios y la cara y las piernas
    no existirian en ninguna parte de la VRAM.
    """
    out = []
    ny = lado_y // 8
    nx = lado_x // 8
    for fy in range(ny):
        for fx in range(nx):
            out.append((fx, fy, tile + fy * FILA_ENTRE_FILAS + fx))
    return out


def pintar(objs, cgram, vram, nombre, lado_grande):
    """Pinta los objetos en un lienzo de 256x224.

    lado_grande es el tamano que se da a los objetos con el bit de tamano
    encendido; los demas son siempre de 8 px. Los volteos horizontal y
    vertical se aplican al sprite ENTERO, no al tile suelto, que es como lo
    hace la SNES.
    """
    SALIDA.mkdir(exist_ok=True)
    img = Image.new('RGBA', (256, 224), (0, 0, 0, 0))
    px = img.load()
    # EN LA SNES EL OBJETO DE MENOR INDICE VA DELANTE: se pinta de 127 a 0
    # para que el de indice bajo quede encima, que es lo que hace el hardware.
    for o in reversed(objs):
        if not (o['tile'] or o['pal'] or (o['yb'] & 0xFC)):
            continue
        if lado_grande == 'grande':
            ancho = alto_obj = 16 if o['grande'] else 8
        elif lado_grande == 'alto':
            # 8 de ancho y 16 de alto: con los tiles 0,2,4,6 que usa el juego
            ancho, alto_obj = (8, 16) if o['grande'] else (8, 8)
        elif lado_grande == 'todo8':
            ancho = alto_obj = 8
        else:
            ancho = alto_obj = lado_grande if o['grande'] else 8
        for fx, fy, t in _tiles_de(ancho, alto_obj, o['tile']):
            pat = tile_4bpp(vram, addr_tile(t))
            if pat is None:
                continue
            for yy in range(8):
                for xx in range(8):
                    v = int(pat[yy, xx])
                    if v == 0:
                        continue
                    lx = fx * 8 + xx
                    ly = fy * 8 + yy
                    if o['hflip']:
                        lx = ancho - 1 - lx
                    if o['vflip']:
                        ly = alto_obj - 1 - ly
                    sy = o['y'] + ly
                    sx = o['x'] + lx
                    if not (0 <= sx < 256 and 0 <= sy < 224):
                        continue
                    c = color(cgram, 128 + o['pal'] * 16 + v)
                    px[sx, sy] = (c[0], c[1], c[2], 255)
    ruta = SALIDA / f'sprites_{nombre}.png'
    img.resize((256 * 3, 224 * 3), Image.NEAREST).save(ruta)
    return ruta


if __name__ == '__main__':
    main()
