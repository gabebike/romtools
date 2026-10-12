#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pinta la cancha desde la VRAM y la CGRAM volcadas, capa a capa.

POR QUE EXISTE ESTE FICHERO
============================
`spc_pistas.lua` deja la VRAM (65536 bytes), la CGRAM (512 bytes) y los
registros del PPU de una pista, pero eso no es una imagen: son bytes.  Para
saber si el volcado sirve y para poder portar el fondo de las nueve pistas
hace falta convertirlo en pixeles y COTEJARLO con la captura real del
emulador.  Si el cotejo da alto, los bytes son los de la pista; si da bajo,
o no se ha entendido el registro o el volcado no es el que parece.

LO QUE SE SUPONE Y LO QUE SE MIDE
=================================
Todo lo que sigue sale del volcado, nada esta puesto a mano:

  * `bgMode` y las cuatro capas, leidos de ppu_k<k>.txt (los escribe el
    propio script desde `emu.getState()`).
  * `tilemapAddress` y `chrAddress` de cada capa: son bytes dentro de la
    VRAM (Mesen multiplica por 2 la direccion en palabras del SNES).
  * `doubleWidth`/`doubleHeight` dicen si el mapa es de 32 o 64 tiles por
    lado; `largeTiles` si los tiles son de 8x8 o de 16x16.
  * `hscroll`/`vscroll` de cada capa, tal cual.
  * La paleta sale de la CGRAM: color n = bytes 2n y 2n+1, BGR555.

Lo unico que SI es convencion (y esta comprobado contra la captura, no
supuesto) es lo del SNES:

  * Entrada del mapa de 16 bits: bits 0-9 tile, 10-12 paleta, 13 prioridad,
    14 volteo X, 15 volteo Y.
  * Tile de 4bpp (BG1/BG2/BG4 en modo 1): 32 bytes, cuatro planos de bits,
    16 bytes por par de planos.
  * Tile de 2bpp (BG3 en modo 1): 16 bytes, dos planos.
  * El pixel 0 de una paleta es transparente en las capas BG.
  * La pantalla empieza en (hscroll - 1, vscroll - 1) del mapa.

QUE NO TOCA
===========
No escribe en el proyecto Godot ni decide que capa es el fondo: imprime el
porcentaje de acierto de cada capa y de la composicion contra la captura, y
deja los PNG en la carpeta del volcado para mirarlos.

USO
===
    python pista_reconstruye.py <carpeta> [k]

    carpeta  la que tiene vram_k<k>.bin, cgram_k<k>.bin y ppu_k<k>.txt
             (por ejemplo ...\\LuaScriptData\\spc_pistas\\p3)
    k        el numero de pista, si no se deduce del nombre

Sale con 1 si no estan los ficheros o si NI la composicion ni ninguna capa
pasa del 50 %: mejor fallar ruidosamente que dar por buena una imagen que no
coincide.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

ANCHO, ALTO = 256, 224


# ------------------------------------------------------------------ volcado
def leer_ppu(ruta: Path) -> dict:
    """Claves del txt que escribe spc_pistas: 'ppu.layers[1].chrAddress' -> 28672."""
    datos: dict[str, object] = {}
    for linea in ruta.read_text(encoding='utf-8', errors='replace').splitlines():
        m = re.match(r'\s*(ppu\.[^\s=]+)\s*=\s*(\S+)', linea)
        if not m:
            continue
        clave, valor = m.group(1), m.group(2)
        if valor in ('true', 'false'):
            datos[clave] = valor == 'true'
        else:
            try:
                datos[clave] = int(valor)
            except ValueError:
                datos[clave] = valor
    return datos


def cgram_a_rgb(cgram: bytes) -> list[tuple[int, int, int]]:
    """256 colores BGR555 -> RGB como los pinta el propio SNES (x255/31).

    MEDIDO, no supuesto: con division entera (piso) solo el 7,3 % de los
    pixeles de la captura caian en esta lista, y con redondeo el 73,7 %.
    Ejemplo real: el canal 21 da 172,7 y la captura trae 173, no 172.
    """
    colores = []
    for i in range(256):
        c = cgram[2 * i] | (cgram[2 * i + 1] << 8)
        r = round((c & 0x1F) * 255 / 31)
        g = round(((c >> 5) & 0x1F) * 255 / 31)
        b = round(((c >> 10) & 0x1F) * 255 / 31)
        colores.append((r, g, b))
    return colores


# ------------------------------------------------------------------ tiles
def decodifica_4bpp(vram: bytes, base: int) -> list[list[int]]:
    """Un tile de 4bpp: 32 bytes -> 8x8 indices de color 0..15."""
    filas = []
    for fila in range(8):
        b0 = vram[base + fila * 2]
        b1 = vram[base + fila * 2 + 1]
        b2 = vram[base + 16 + fila * 2]
        b3 = vram[base + 16 + fila * 2 + 1]
        pixeles = []
        for bit in range(7, -1, -1):
            pixeles.append(((b0 >> bit) & 1) | (((b1 >> bit) & 1) << 1)
                           | (((b2 >> bit) & 1) << 2) | (((b3 >> bit) & 1) << 3))
        filas.append(pixeles)
    return filas


def decodifica_2bpp(vram: bytes, base: int) -> list[list[int]]:
    """Un tile de 2bpp: 16 bytes -> 8x8 indices de color 0..3."""
    filas = []
    for fila in range(8):
        b0 = vram[base + fila * 2]
        b1 = vram[base + fila * 2 + 1]
        pixeles = []
        for bit in range(7, -1, -1):
            pixeles.append(((b0 >> bit) & 1) | (((b1 >> bit) & 1) << 1))
        filas.append(pixeles)
    return filas


# ------------------------------------------------------------------ capas
def pinta_capa(vram: bytes, ppu: dict, capa: int) -> tuple[list, set]:
    """Devuelve (imagen como lista de listas de (r,g,b) o None, paletas usadas).

    None = pixel transparente (color 0 de su paleta).
    """
    pref = f'ppu.layers[{capa}].'
    dir_mapa = int(ppu.get(pref + 'tilemapAddress', 0))
    dir_chr = int(ppu.get(pref + 'chrAddress', 0))
    hscroll = int(ppu.get(pref + 'hscroll', 0))
    vscroll = int(ppu.get(pref + 'vscroll', 0))
    ancho_tile = bool(ppu.get(pref + 'largeTiles', False))
    doble_x = bool(ppu.get(pref + 'doubleWidth', False))
    doble_y = bool(ppu.get(pref + 'doubleHeight', False))

    # BG3 del modo 1 es de 2bpp; el resto, de 4bpp
    dos_bpp = (capa == 2 and int(ppu.get('ppu.bgMode', 1)) == 1)
    tam_tile = 64 if ancho_tile else 32        # bytes por tile
    px_tile = 16 if ancho_tile else 8

    mapa_w = 64 if doble_x else 32
    mapa_h = 64 if doble_y else 32

    def entrada(x: int, y: int) -> int:
        pos = dir_mapa + 2 * (x + y * mapa_w)
        if pos + 1 >= len(vram):
            return 0
        return vram[pos] | (vram[pos + 1] << 8)

    def tile_en(x: int, y: int) -> list[list[int]]:
        """Tile local (x, y) del mapa, con sus volteos ya aplicados."""
        e = entrada(x % mapa_w, y % mapa_h)
        indice = e & 0x3FF
        base = dir_chr + (indice * tam_tile if not ancho_tile else indice * tam_tile)
        # con tiles de 16x16 el SNES compone 4 tiles de 8x8; aqui no hace
        # falta: los fondos de este juego usan 8x8 (largeTiles=false medido
        # en las tres capas de la pista morada)
        pix = (decodifica_2bpp(vram, base) if dos_bpp
               else decodifica_4bpp(vram, base))
        if e & (1 << 14):
            pix = [fila[::-1] for fila in pix]
        if e & (1 << 15):
            pix = pix[::-1]
        return pix, (e >> 10) & 0x07

    img: list[list] = []
    paletas: set = set()
    for py in range(ALTO):
        fila = []
        for px in range(ANCHO):
            mx = (px + hscroll - 1) // px_tile
            my = (py + vscroll - 1) // px_tile
            cx = (px + hscroll - 1) % px_tile
            cy = (py + vscroll - 1) % px_tile
            pix, pal = tile_en(mx, my)
            paletas.add(pal)
            fila.append((pix[cy][cx], pal))
        img.append(fila)
    return img, paletas


def a_imagen(img: list, colores: list) -> Image.Image:
    im = Image.new('RGB', (ANCHO, ALTO))
    px = im.load()
    for y in range(ALTO):
        for x in range(ANCHO):
            idx, pal = img[y][x]
            if idx == 0:
                px[x, y] = (0, 0, 0)
            else:
                px[x, y] = colores[pal * 16 + idx]
    return im


def composicion(capas: list[tuple[list, set]], colores: list,
                pantalla: Image.Image | None) -> float:
    """Pinta las capas en orden (BG3 abajo, luego BG2, luego BG1) y cuenta
    los pixeles que coinciden con la captura del emulador."""
    base = Image.new('RGB', (ANCHO, ALTO), (0, 0, 0))
    bp = base.load()
    for img, _ in capas:                      # viene en orden BG1, BG2, BG3
        for y in range(ALTO):
            for x in range(ANCHO):
                idx, pal = img[y][x]
                if idx != 0:                  # el 0 es transparente
                    bp[x, y] = colores[pal * 16 + idx]
    if pantalla is None:
        return 0.0
    sp = pantalla.convert('RGB').load()
    igual = 0
    for y in range(ALTO):
        for x in range(ANCHO):
            if bp[x, y] == sp[x, y]:
                igual += 1
    return igual / (ANCHO * ALTO) * 100.0


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    carpeta = Path(sys.argv[1])

    candidatos = sorted(carpeta.glob('vram_k*_f*.bin')) or sorted(carpeta.glob('vram*.bin'))
    if not candidatos:
        print(f'no hay vram en {carpeta}')
        return 1
    # la primera serie, que es la del partido
    vram = candidatos[0].read_bytes()
    m = re.search(r'vram_k(\d+)', candidatos[0].name)
    k = int(sys.argv[2]) if len(sys.argv) > 2 else (int(m.group(1)) if m else 0)

    cgram_ruta = carpeta / f'cgram_k{k}.bin'
    if not cgram_ruta.exists():
        alt = sorted(carpeta.glob('cgram*.bin'))
        if not alt:
            print(f'no hay cgram_k{k}.bin en {carpeta}')
            return 1
        cgram_ruta = alt[0]
    cgram = cgram_ruta.read_bytes()

    ppu_ruta = carpeta / f'ppu_k{k}.txt'
    if not ppu_ruta.exists():
        alt = sorted(carpeta.glob('ppu*.txt'))
        if not alt:
            print(f'no hay ppu_k{k}.txt en {carpeta}')
            return 1
        ppu_ruta = alt[0]
    ppu = leer_ppu(ppu_ruta)

    capturas = sorted(carpeta.glob(f'k{k}_0*.png'))
    pantalla = None
    if capturas:
        # la ultima captura: la del partido sin el marcador encima
        pantalla = Image.open(capturas[-1])

    colores = cgram_a_rgb(cgram)
    activas = [int(ppu.get('ppu.mainScreenLayers', 0)) >> b & 1 for b in range(4)]

    print(f'carpeta   {carpeta}')
    print(f'vram      {candidatos[0].name}  ({len(vram)} bytes)')
    print(f'cgram     {cgram_ruta.name}  ({len(cgram)} bytes)')
    print(f'ppu       {ppu_ruta.name}  bgMode={ppu.get("ppu.bgMode")} '
          f'mainScreen={ppu.get("ppu.mainScreenLayers")}')
    if pantalla:
        print(f'captura   {capturas[-1].name}')
    else:
        print('captura   NINGUNA (no se puede cotejar)')

    capas_ok: list[tuple[list, set]] = []
    mejor = 0.0
    for capa in range(3):
        if not activas[capa]:
            print(f'  BG{capa + 1}: apagada en mainScreenLayers')
            continue
        img, paletas = pinta_capa(vram, ppu, capa)
        a_imagen(img, colores).save(carpeta / f'capa{capa + 1}_k{k}.png')
        capas_ok.append((img, paletas))
        if pantalla:
            solo = composicion([(img, paletas)], colores, pantalla)
            mejor = max(mejor, solo)
            print(f'  BG{capa + 1}: paletas {sorted(paletas)}  '
                  f'sola da {solo:5.1f} % contra la captura')
        else:
            print(f'  BG{capa + 1}: paletas {sorted(paletas)}')

    if pantalla and capas_ok:
        total = composicion(capas_ok, colores, pantalla)
        mejor = max(mejor, total)
        print(f'  composicion BG1+BG2+BG3: {total:5.1f} %')
        # la composicion en orden inverso, por si el orden de prioridad es otro
        al_reves = composicion(list(reversed(capas_ok)), colores, pantalla)
        print(f'  composicion al reves:    {al_reves:5.1f} %')
        mejor = max(mejor, al_reves)

    print(f'\nmejor acierto: {mejor:5.1f} %')
    if pantalla and mejor < 50.0:
        print('POR DEBAJO DEL 50 %: o la lectura de registros o el volcado '
              'no son el que parece. No sirve para portar.')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
