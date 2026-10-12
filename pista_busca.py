# busca_bg1.py - MEDIR que layout de mapa y que scroll hacen acertar BG1.
#
# No se supone nada: se prueban los layouts que el hardware del SNES puede
# tener para un mapa de 64x64 (lineal y por bloques de 32x32) y todos los
# desplazamientos de scroll de -16 a +16 px, y se cuenta pixeles iguales a
# la captura del emulador.  Gana lo que mas acierte.
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

ANCHO, ALTO = 256, 224


def leer_ppu(ruta):
    datos = {}
    for linea in ruta.read_text(encoding='utf-8', errors='replace').splitlines():
        m = re.match(r'\s*(ppu\.[^\s=]+)\s*=\s*(\S+)', linea)
        if not m:
            continue
        k, v = m.group(1), m.group(2)
        if v in ('true', 'false'):
            datos[k] = v == 'true'
        else:
            try:
                datos[k] = int(v)
            except ValueError:
                datos[k] = v
    return datos


def cgram_rgb(cgram):
    col = np.zeros((256, 3), np.uint8)
    for i in range(256):
        c = cgram[2 * i] | (cgram[2 * i + 1] << 8)
        col[i] = [round((c & 0x1F) * 255 / 31),
                  round(((c >> 5) & 0x1F) * 255 / 31),
                  round(((c >> 10) & 0x1F) * 255 / 31)]
    return col


def decodifica_4bpp(vram, base):
    t = np.zeros((8, 8), np.uint8)
    for fila in range(8):
        b0 = vram[base + fila * 2]
        b1 = vram[base + fila * 2 + 1]
        b2 = vram[base + 16 + fila * 2]
        b3 = vram[base + 16 + fila * 2 + 1]
        for bit in range(8):
            v = 7 - bit
            t[fila, bit] = (((b0 >> v) & 1) | (((b1 >> v) & 1) << 1)
                            | (((b2 >> v) & 1) << 2) | (((b3 >> v) & 1) << 3))
    return t


def decodifica_2bpp(vram, base):
    t = np.zeros((8, 8), np.uint8)
    for fila in range(8):
        b0 = vram[base + fila * 2]
        b1 = vram[base + fila * 2 + 1]
        for bit in range(8):
            v = 7 - bit
            t[fila, bit] = ((b0 >> v) & 1) | (((b1 >> v) & 1) << 1)
    return t


# layouts posibles para un mapa W x H (en bytes desde tilemapAddress)
def layout_lineal(x, y, w, h):
    return 2 * (x + y * w)


def layout_bloques_fila(x, y, w, h):
    # bloques de 32x32 (0x800 bytes) en orden de fila:  TL TR
    #                                                     BL BR
    bx, by = x // 32, y // 32
    return bx * 0x800 + by * (w // 32) * 0x800 + 2 * ((y % 32) * 32 + (x % 32))


def layout_bloques_col(x, y, w, h):
    # mismo pero en orden de columna:  TL BL
    #                                 TR BR
    bx, by = x // 32, y // 32
    return by * 0x800 + bx * (h // 32) * 0x800 + 2 * ((y % 32) * 32 + (x % 32))


LAYOUTS = {
    'lineal': layout_lineal,
    'bloques_fila': layout_bloques_fila,
    'bloques_col': layout_bloques_col,
}


def pinta(vram, ppu, capa, layout, dos_bpp, fuerza=None, escala=1):
    pref = f'ppu.layers[{capa}].'
    dir_mapa = int(ppu.get(pref + 'tilemapAddress', 0)) * escala
    dir_chr = int(ppu.get(pref + 'chrAddress', 0)) * escala
    ancho_tile = bool(ppu.get(pref + 'largeTiles', False))
    doble_x = bool(ppu.get(pref + 'doubleWidth', False))
    doble_y = bool(ppu.get(pref + 'doubleHeight', False))
    tam = 64 if ancho_tile else 32
    px_tile = 16 if ancho_tile else 8
    mw = 64 if doble_x else 32
    mh = 64 if doble_y else 32
    if fuerza:
        mw, mh = fuerza

    idx_mapa = np.zeros((mh, mw), np.int32)
    pal_mapa = np.zeros((mh, mw), np.int32)
    for y in range(mh):
        for x in range(mw):
            pos = dir_mapa + LAYOUTS[layout](x, y, mw, mh)
            e = vram[pos] | (vram[pos + 1] << 8)
            idx_mapa[y, x] = e & 0x3FF
            pal_mapa[y, x] = (e >> 10) & 7

    def tile_8x8(idx):
        # el SNES envuelve dentro de los 64 KB de VRAM
        base = (dir_chr + int(idx) * 32) & 0xFFFF
        return decodifica_2bpp(vram, base) if dos_bpp else decodifica_4bpp(vram, base)

    tiles = {}
    for idx in np.unique(idx_mapa):
        if not ancho_tile:
            tiles[int(idx)] = tile_8x8(int(idx))
        else:
            # 16x16 = cuatro tiles de 8x8 consecutivos (TL, TR, BL, BR)
            n = int(idx) * 4
            tl, tr = tile_8x8(n), tile_8x8(n + 1)
            bl, br = tile_8x8(n + 2), tile_8x8(n + 3)
            tiles[int(idx)] = np.block([[tl, tr], [bl, br]])

    filas = []
    for y in range(mh):
        filas.append([tiles[int(idx_mapa[y, x])] for x in range(mw)])
    grid = np.block(filas)                      # (mh*px_tile, mw*px_tile)
    pals = np.block([[np.full((px_tile, px_tile), int(pal_mapa[y, x]), np.int32)
                      for x in range(mw)] for y in range(mh)])
    return grid, pals, px_tile


def mejor_contra(grid, pals, colores, pantalla, hs, vs):
    """Prueba desplazamientos dx,dy alrededor del scroll leido."""
    alto_mapa, ancho_mapa = grid.shape
    BIGi = np.tile(grid, (2, 2))
    BIGp = np.tile(pals, (2, 2))
    cap = pantalla
    best = (-1.0, 0, 0, 0.0)
    for dy in range(-16, 17):
        y0 = (vs - 1 + dy) % alto_mapa
        if y0 + ALTO > BIGi.shape[0]:
            continue
        for dx in range(-16, 17):
            x0 = (hs - 1 + dx) % ancho_mapa
            if x0 + ANCHO > BIGi.shape[1]:
                continue
            idx = BIGi[y0:y0 + ALTO, x0:x0 + ANCHO]
            pal = BIGp[y0:y0 + ALTO, x0:x0 + ANCHO]
            rgb = colores[pal * 16 + idx]        # (ALTO, ANCHO, 3)
            opaco = idx != 0
            if not opaco.any():
                continue
            igual = (rgb == cap).all(axis=2)
            pct = float((igual & opaco).sum()) / (ALTO * ANCHO) * 100
            if pct > best[0]:
                best = (pct, dx, dy, float(opaco.mean()) * 100)
    return best


def main():
    carpeta = Path(sys.argv[1])
    k = sys.argv[2] if len(sys.argv) > 2 else '1'
    vram = sorted(carpeta.glob(f'vram_k{k}_f*.bin'))[0].read_bytes()
    cgram = (carpeta / f'cgram_k{k}.bin').read_bytes()
    ppu = leer_ppu(carpeta / f'ppu_k{k}.txt')
    caps = sorted(carpeta.glob(f'k{k}_0*.png'))
    if len(sys.argv) > 3:
        caps = [c for c in caps if c.name == sys.argv[3]]
    cap_ruta = caps[-1]
    cap = np.array(Image.open(cap_ruta).convert('RGB'))
    colores = cgram_rgb(cgram)
    activas = int(ppu.get('ppu.mainScreenLayers', 0))
    print(f'carpeta {carpeta.name}  mainScreen={activas}  '
          f'bits = ' + ' '.join(f'BG{i + 1}{"*" if (activas >> i) & 1 else "-"}'
                                for i in range(4)) + ' * = visible')
    print(f'captura {cap_ruta.name}  {cap.shape[1]}x{cap.shape[0]}\n')
    for capa in range(3):
        pref = f'ppu.layers[{capa}].'
        hs = int(ppu.get(pref + 'hscroll', 0))
        vs = int(ppu.get(pref + 'vscroll', 0))
        dos_bpp = (capa == 2 and int(ppu.get('ppu.bgMode', 1)) == 1)
        print(f'BG{capa + 1}: map={int(ppu.get(pref + "tilemapAddress", 0))} '
              f'chr={int(ppu.get(pref + "chrAddress", 0))} h={hs} v={vs} '
              f'16x16={bool(ppu.get(pref + "largeTiles", False))} '
              f'doble={bool(ppu.get(pref + "doubleWidth", False))}x'
              f'{bool(ppu.get(pref + "doubleHeight", False))} '
              f'{"VISIBLE" if (activas >> capa) & 1 else "no visible"}')
        opciones = [(n, n, None) for n in LAYOUTS]
        opciones += [(n + '/32', n, (32, 32)) for n in LAYOUTS]
        for escala in (1, 2):
            tabla = []
            for etiq, nombre, fuerza in opciones:
                grid, pals, _ = pinta(vram, ppu, capa, nombre, dos_bpp,
                                      fuerza, escala)
                pct, dx, dy, cob = mejor_contra(grid, pals, colores, cap, hs, vs)
                tabla.append((pct, etiq, dx, dy, cob))
            mejor = max(tabla)
            print(f'    escala x{escala}: mejor {mejor[0]:5.1f} %  '
                  f'({mejor[1]}) dx={mejor[2]:+d} dy={mejor[3]:+d} '
                  f'opaco={mejor[4]:5.1f} %')
        print()


if __name__ == '__main__':
    main()
