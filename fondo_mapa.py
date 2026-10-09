"""
fondo_mapa.py - DONDE ESTA EL TILEMAP DE LA GRADA EN LA VRAM.

La pista morada (pantalla6_f1) tiene en las filas 0-46 una grada con
pilastrones; la pista azul (orig400) tiene ahi fondo liso.  Este script
busca, dentro del volcado de VRAM de la sesion morada, la combinacion de

    direccion del tilemap  x  direccion base de los tiles  x  tamano
    del mapa  x  desplazamiento (el pan del arranque, medido en +1,+1)

que reproduce esas filas de la pantalla.

Para que sirve: una vez sabido en que direccion de la VRAM estan los tiles
de la grada, se buscan esos mismos bytes en el ROM.  Si estan sin comprimir,
se pueden sacar los fondos de las otras ocho pistas sin necesidad de un
volcado del emulador para cada una.

Uso:  python fondo_mapa.py [fila_max]
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DATOS = Path(r'K:\Documents\Mesen2\LuaScriptData\Example')
FILA_MAX = int(sys.argv[1]) if len(sys.argv) > 1 else 46


def color(cgram: bytes, i: int) -> tuple[int, int, int]:
    w = cgram[i * 2] | (cgram[i * 2 + 1] << 8)
    r, g, b = w & 31, (w >> 5) & 31, (w >> 10) & 31
    return ((r << 3) | (r >> 2), (g << 3) | (g >> 2), (b << 3) | (b >> 2))


def objetos(oam: bytes):
    out = []
    for i in range(128):
        x, y, tile, attr = oam[i * 4:i * 4 + 4]
        alto = oam[512 + i // 4]
        x |= ((alto >> ((i % 4) * 2)) & 1) << 8
        grande = (alto >> ((i % 4) * 2 + 1)) & 1
        out.append(dict(x=x, y=y, tile=tile | ((attr & 1) << 8),
                        pal=(attr >> 1) & 7, grande=grande, yb=alto,
                        attr=attr))
    return out


def mascara_sprites(oam: bytes, w: int, h: int) -> np.ndarray:
    m = np.zeros((h, w), dtype=bool)
    for o in objetos(oam):
        if not (o['tile'] or o['pal'] or (o['yb'] & 0xFC)):
            continue
        ancho = alto = 16 if o['grande'] else 8
        for fy in range(alto // 8):
            for fx in range(ancho // 8):
                x0, y0 = o['x'] + fx * 8, o['y'] + fy * 8
                if x0 >= w or y0 >= h:
                    continue
                m[y0:min(y0 + 8, h), x0:min(x0 + 8, w)] = True
    return m


def tiles_4bpp(vram: bytes) -> np.ndarray:
    """Todos los tiles de 4bpp alineados a 32 bytes: (n, 8, 8)."""
    b = np.frombuffer(vram, dtype=np.uint8)
    n = len(b) // 32
    d = b[:n * 32].reshape(n, 32)
    px = np.zeros((n, 8, 8), dtype=np.uint8)
    for fila in range(8):
        b0 = d[:, fila * 2].astype(np.uint16)
        b1 = d[:, fila * 2 + 1].astype(np.uint16)
        b2 = d[:, fila * 2 + 16].astype(np.uint16)
        b3 = d[:, fila * 2 + 17].astype(np.uint16)
        for c in range(8):
            bit = np.uint16(7 - c)
            px[:, fila, c] = ((b0 >> bit) & 1) | (((b1 >> bit) & 1) << 1) | \
                (((b2 >> bit) & 1) << 2) | (((b3 >> bit) & 1) << 3)
    return px


def main():
    pantalla = np.array(Image.open(DATOS / 'pantalla6_f1.png').convert('RGB'))
    cgram = (DATOS / 'cgram6.bin').read_bytes()
    vram = (DATOS / 'vram64k.bin').read_bytes()
    oam = (DATOS / 'oam6_f1.bin').read_bytes()
    h, w = pantalla.shape[:2]
    filas = FILA_MAX + 1
    ncx, ncy = w // 8, (filas + 7) // 8
    print(f'pantalla {w}x{h}; evaluando filas 0-{FILA_MAX} '
          f'({ncx}x{ncy} cajas)')

    mus = mascara_sprites(oam, w, h)
    libre = ~mus[:ncy * 8, :]
    ref = pantalla[:ncy * 8, :]
    n_libre = int(libre.sum())
    print(f'{n_libre} px sin sprite')

    cgram_a = np.array([color(cgram, i) for i in range(256)], dtype=np.uint8)
    pals = cgram_a[:128].reshape(8, 16, 3)     # paletas BG (CGRAM 0-127)

    t = tiles_4bpp(vram)
    print(f'{len(t)} tiles de 4bpp decodificados')

    v = np.frombuffer(vram, dtype='<u2')

    mejores = []
    configs = []
    for mb in range(0, len(vram) - 0x800, 0x800):
        for W, H in ((32, 32), (64, 32), (32, 64), (64, 64)):
            if mb // 2 + W * H <= len(v):
                configs.append((mb, W, H))
    print(f'{len(configs)} tilemaps candidatos')

    for mb, W, H in configs:
        mapa = v[mb // 2:mb // 2 + W * H].reshape(H, W)
        for bgbase in range(0, len(vram), 0x1000):
            tiles = (mapa[:ncy, :ncx] & 0x3FF) + bgbase // 32
            if tiles.max() >= len(t):
                continue
            pala = ((mapa[:ncy, :ncx] >> 10) & 7).astype(np.int64)
            hf = (mapa[:ncy, :ncx] >> 14) & 1
            vf = (mapa[:ncy, :ncx] >> 15) & 1
            bloque = t[tiles]                      # (ncy, ncx, 8, 8)
            # volteos por caja
            bloque = np.where(hf[..., None, None], bloque[..., :, ::-1],
                              bloque)
            bloque = np.where(vf[..., None, None], bloque[..., ::-1, :],
                              bloque)
            col = pals[pala]                       # (ncy, ncx, 16, 3)
            ix = np.arange(ncy).reshape(ncy, 1, 1, 1)
            iy = np.arange(ncx).reshape(1, ncx, 1, 1)
            pix = col[ix, iy, bloque]              # (ncy, ncx, 8, 8, 3)
            img_rgb = pix.transpose(0, 2, 1, 3, 4).reshape(
                ncy * 8, ncx * 8, 3)
            ok = np.all(img_rgb == ref, axis=-1)
            frac = float((ok & libre).sum()) / n_libre
            mejores.append((frac, mb, W, H, bgbase))

    mejores.sort(reverse=True)
    print('\n=== mejores combinaciones ===')
    for frac, mb, W, H, bgbase in mejores[:25]:
        print(f'  {100 * frac:6.2f} %  tilemap 0x{mb:04X} '
              f'{W}x{H}  tiles en 0x{bgbase:04X}')


if __name__ == '__main__':
    main()
