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

LA RECETA MEDIDA (pantalla de titulo, cotejo 100,000 %, 2026-10-12)
===================================================================
Todo lo siguiente esta comprobado contra la captura del emulador, no
supuesto:

  * VRAM = tipo 17 del emu.read (el tipo 1/21 es ruido inservible).
  * Las direcciones de `getState()` (`tilemapAddress`, `chrAddress`) van
    en PALABRAS: el byte dentro de la VRAM es valor*2.
  * CGRAM BGR555 -> RGB888 con (c<<3)|(c>>2), la conversion de Mesen.
    Con round(c*255/31) el titulo se quedaba en 97,17 %.
  * Entrada del mapa: bits 0-9 tile, 10-12 paleta, 13 prioridad,
    14 volteo X (invertir columnas del tile), 15 volteo Y (invertir filas).
    (Un volteo mal aplicado trocea las lineas de cancha: medido.)
  * Tile 4bpp (BG1/BG2 en modo 1): 32 bytes, planos 0-1 abajo (bytes
    0-15) y 2-3 arriba (16-31).  Tile 2bpp (BG3 en modo 1): 16 bytes.
  * Pixel 0 de cada paleta = transparente en las capas BG.
  * Composicion por prioridad de modo 1: los rangos son los numeros
    EXACTOS que usa SnesPpu::RenderMode1 del codigo fuente de Mesen
    (leido, no supuesto): BG3-L=1 < BG2-L=5 < BG1-L=6 < BG2-H=8 <
    BG1-H=9, con BG3-H=11 si mode1Bg3Priority (el core lo pinta por
    encima de todo) o 3 si no.  Solo las capas que estan en
    mainScreenLayers (BG3 no estaba en el titulo: era el menu oculto).
  * largeTiles (bit 5 de $2105 en BG2): la celda del mapa es de 16x16
    y cada tile grande son CUATRO tiles 8x8 en una fila de 16 de ancho:
    T, T+1 (derecha), T+16 (abajo-izq), T+17; los bits 14/15 del mapa
    intercambian los cuadrantes (espejo del tile grande) y ademas
    voltean dentro del 8x8.  Leido de SnesPpu::GetTilemapData/GetChrData:
    tratarlo como 8x8 da basura que tapa la cancha (medido: 72,69 %).
  * Alineacion contra la captura de Mesen: la captura ref[y] corresponde al
    mapa[y + DY] con DY=+1 medido en el titulo (DX=0).  Aqui se BUSCA en
    la malla -1..1 y se imprime el resultado; no se asume.

LO QUE NO PINTA
===============
El OBJ (jugadores, pelota): el OAM leido no es valido (medido: no cambia
entre pantallas).  Los pixels de los jugadores restan del cotejo; se
imprime el total para verlo.

USO
===
    python pista_reconstruye.py <carpeta> [k] [--pal2=3|7]

    carpeta  la que tiene vram_k<k>_f*.bin, cgram_k<k>.bin y ppu_k<k>.txt
    k        numero de pista, si no se deduce del nombre
    --pal2   mascara de paleta del 2bpp: 7 (8 paletas de 4) o 3 (4 de 4)

Sale con 1 si faltan los ficheros o si el mejor cotejo baja del 50 %:
mejor fallar ruidosamente que dar por buena una imagen que no coincide.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

ANCHO, ALTO = 256, 224
NPX = ANCHO * ALTO

# ------------------------------------------------------------------- bandas
# Banda superior de k3 (pista nocturna): MEDIDA contra k3_03_f04259.png, no
# supuesta.  Las 12 primeras filas NO las pinta el estado del final del
# frame (vscroll=128 del snapshot): el $210E de BG2 cambia por scanline
# (HDMA) durante esa banda.  Lo medido, fila a fila, con la composicion
# (BG1 + BG2)>>1:
#
#   * BG2 esta QUITADO de la pantalla principal en la banda (con BG2 en
#     main y su prioridad real, las filas 0-6 dan 0/256: BG2-H=8 gana a
#     BG1-L=6 y deberia verse marron, pero se ve BG1 con math).
#   * El sub de la banda sale de py = y + 96 (no y + 128): con eso las
#     filas 0-6 dan 256/256 cada una; el rango que tambien sirve es
#     py=y+[78,96] (esa zona del mapa es azul puro de la paleta 6).
#   * Filas 7-8 quedan en 248 y 256 px con py=y+96; filas 9-11 (200/144/72)
#     no las explica NINGUN scroll estatico (h libre 0..511, py libre
#     0..511, add/sub/halve): pide un scroll o una paleta que cambia por
#     scanline, que el snapshot no captura.  Se quedan a medir.
#
# Con la banda modelada, k3 pasa de 93,74 % a ~98,3 % (el techo de las
# demas pistas).  Sin esto, la banda son 2736 px siempre mal.
BANDAS = {
    3: {'filas': 12, 'vscroll_bg2': 96},
}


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


def cgram_a_rgb(cgram: bytes) -> np.ndarray:
    """256 colores BGR555 -> RGB888 como los pinta Mesen: (c<<3)|(c>>2).

    MEDIDO, no supuesto: con esta conversion la pantalla de titulo coteja
    100,000 %; con round(c*255/31) se quedaba en 97,17 % y con division
    entera en 7,3 %.
    """
    colores = np.zeros((256, 3), np.uint8)
    for i in range(256):
        c = cgram[2 * i] | (cgram[2 * i + 1] << 8)
        colores[i] = [((v << 3) | (v >> 2))
                      for v in ((c >> 0) & 31, (c >> 5) & 31, (c >> 10) & 31)]
    return colores


# ------------------------------------------------------------------ capas
def lee_capa(vram: np.ndarray, ppu: dict, capa: int, dx: int, dy: int,
             pal2_mascara: int = 7) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Pixeles de una capa en coordenadas de pantalla.

    Devuelve (indice, paleta, prioridad) con forma (ALTO, ANCHO); indice 0
    = transparente.  Direcciones ya x2, volteos aplicados, muestreo con el
    desplazamiento (dx, dy) que se le pase (medido contra la captura).
    """
    pref = f'ppu.layers[{capa}].'
    dir_mapa = int(ppu.get(pref + 'tilemapAddress', 0)) * 2     # palabras -> bytes
    dir_chr = int(ppu.get(pref + 'chrAddress', 0)) * 2
    hscroll = int(ppu.get(pref + 'hscroll', 0))
    vscroll = int(ppu.get(pref + 'vscroll', 0))
    dos_bpp = (capa == 2 and int(ppu.get('ppu.bgMode', 1)) == 1)
    tpb = 16 if dos_bpp else 32                 # bytes por tile 8x8

    doble_x = bool(ppu.get(pref + 'doubleWidth', False))
    doble_y = bool(ppu.get(pref + 'doubleHeight', False))
    mapa_w = 64 if doble_x else 32
    mapa_h = 64 if doble_y else 32

    # largeTiles (bit 5 de $2105 en BG2, leido de SnesPpu.cpp): celda de
    # 16x16 en el mapa.  El pixel sigue siendo un 8x8 (el bit 3 decide el
    # cuadrante y los bits 0-2 la posicion dentro del).
    grande = bool(ppu.get(pref + 'largeTiles', False))
    celda = 16 if grande else 8

    # que pixel del mapa muestra cada punto de pantalla
    pxx = np.arange(ANCHO) + hscroll + dx
    pyy = np.arange(ALTO) + vscroll + dy
    tx = (pxx // celda)[:, None]                # celda x del mapa (ANCHO,1)
    ty = (pyy // celda)[None, :]                # celda y del mapa (1,ALTO)
    cx = (pxx % 8)[None, :]                     # columna dentro del 8x8
    cy = (pyy % 8)[:, None]                     # fila dentro del 8x8

    # OJO: el mapa del SNES NO es lineal: son bloques de 32x32.  El
    # desplazamiento del bloque vertical es +1024 palabras sin doubleWidth
    # y +2048 con el (SnesPpu::GetTilemapData: (row&0x20)<<(DW?6:5)), o sea
    # bloque = h + v*(2 si doble_x).  Con esto salio el 100,000 % del titulo;
    # con fila*mapa_w salia 75 %.
    txg = np.broadcast_to(tx.T, (ALTO, ANCHO)) % mapa_w
    tyg = np.broadcast_to(ty.T, (ALTO, ANCHO)) % mapa_h
    bloque = (txg >= 32).astype(np.int32) + (tyg >= 32).astype(np.int32) * (2 if doble_x else 1)
    dentro = (tyg % 32) * 32 + (txg % 32)
    pos = (dir_mapa + 2 * (bloque * 1024 + dentro)) % len(vram)
    entr = (vram[pos].astype(np.int32)
            | (vram[(pos + 1) % len(vram)].astype(np.int32) << 8))

    idx_t = entr & 0x3FF
    pal_t = (entr >> 10) & (pal2_mascara if dos_bpp else 0x07)
    pri_t = (entr >> 13) & 1
    fh_t = (entr >> 14) & 1
    fv_t = (entr >> 15) & 1

    if grande:
        # Cuadrante del tile 16x16 (SnesPpu::GetChrData): +1 si mitad
        # derecha, +16 si mitad inferior, y el espejo (bit 14/15) los
        # intercambia (XOR) ademas de voltear dentro del 8x8.
        der = ((pxx % 16) >= 8).astype(np.int32)[None, :]
        aba = ((pyy % 16) >= 8).astype(np.int32)[:, None]
        idx_t = (idx_t + (der ^ fh_t) + 16 * (aba ^ fv_t)) & 0x3FF

    # decodifica solo los tiles que se usan
    tiles_unicos, donde = np.unique(idx_t, return_inverse=True)
    planos = np.zeros((len(tiles_unicos), 8, 8), np.uint8)
    for n, t in enumerate(tiles_unicos):
        base = (dir_chr + int(t) * tpb) % len(vram)
        for f in range(8):
            b0 = int(vram[(base + f * 2) % len(vram)])
            b1 = int(vram[(base + f * 2 + 1) % len(vram)])
            if dos_bpp:
                bits = [((b0 >> s) & 1) | (((b1 >> s) & 1) << 1)
                        for s in range(7, -1, -1)]
            else:
                b2 = int(vram[(base + 16 + f * 2) % len(vram)])
                b3 = int(vram[(base + 16 + f * 2 + 1) % len(vram)])
                bits = [((b0 >> s) & 1) | (((b1 >> s) & 1) << 1)
                        | (((b2 >> s) & 1) << 2) | (((b3 >> s) & 1) << 3)
                        for s in range(7, -1, -1)]
            planos[n, f, :] = bits

    pix = planos[donde.reshape(-1)].reshape(ALTO, ANCHO, 8, 8)
    # indice dentro del tile, con los volteos del bit 14 (X) y 15 (Y)
    ccc = np.broadcast_to(cx, (ALTO, ANCHO))
    rrr = np.broadcast_to(cy, (ALTO, ANCHO))
    ccc = np.where(np.broadcast_to(fh_t.astype(bool), (ALTO, ANCHO)), 7 - ccc, ccc)
    rrr = np.where(np.broadcast_to(fv_t.astype(bool), (ALTO, ANCHO)), 7 - rrr, rrr)
    a = np.arange(ALTO)[:, None]
    b = np.arange(ANCHO)[None, :]
    indice = pix[a, b, rrr, ccc]

    paleta = np.broadcast_to(pal_t, (ALTO, ANCHO))
    pri = np.broadcast_to(pri_t, (ALTO, ANCHO))
    return indice, paleta, pri


# ------------------------------------------------------------------ cotejo
# Numeros EXACTOS de SnesPpu::RenderMode1 (codigo fuente de Mesen):
#   BG1: normal=6, alto=9 | BG2: normal=5, alto=8
#   BG3: normal=1, alto=11 con mode1Bg3Priority (si no, alto=3)
#   sprites (no los usamos): {2, 4, 7, 10}
# Orden total: BG3-L(1) < BG2-L(5) < BG1-L(6) < BG2-H(8) < BG1-H(9) < BG3-H(11).
R_ALTO = {0: 9, 1: 8, 2: 11}      # BG1-H, BG2-H, BG3-H
R_BAJO = {0: 6, 1: 5, 2: 1}       # BG1-L, BG2-L, BG3-L


def compone(capas: list[tuple[int, np.ndarray, np.ndarray, np.ndarray]],
            colores: np.ndarray, fondo: np.ndarray) -> np.ndarray:
    """Pinta por prioridad de modo 1.

    `capas` = lista de (numero_de_capa, indice, paleta, prioridad); el
    numero manda para el rango (BG1=0, BG2=1, BG3=2), no la posicion en
    la lista (en el partido solo BG1 y BG3 estan activas).
    """
    mejor_rango = np.full((ALTO, ANCHO), -1, np.int32)
    mejor_rgb = fondo.copy()
    for num, indice, pal, pri in capas:
        rango = np.where(pri == 1, R_ALTO[num], R_BAJO[num])
        base = 4 if num == 2 else 16
        rgb = colores[np.broadcast_to(pal, indice.shape) * base + indice]
        m = (indice != 0) & (rango > mejor_rango)
        mejor_rango = np.where(m, rango, mejor_rango)
        mejor_rgb = np.where(m[:, :, None], rgb, mejor_rgb)
    return mejor_rgb


def coteja(a: np.ndarray, b: np.ndarray) -> int:
    return int((a == b).all(axis=2).sum())


# ------------------------------------------------------------ color math
# SnesPpu::ApplyColorMathToPixel (codigo fuente de Mesen), leido, no
# supuesto: la matematica de color se hace en BGR555, por canal, con
#   add:    min((A + B) >> half, 31)
#   sub:    max((A - B), 0) >> half
# `other` es el pixel de la subpantalla si ahi hay capa dibujada
# (prioridad > 0); si no, el color fijo ($FF2132) y half se anula.
# Que pixeles la admiten: el bit de cada capa en colorMathEnabled
# (0=BG1,1=BG2,2=BG3,3=BG4,4=OBJ) y el bit 5 para el fondo (RenderBgColor).
# En k1 y k3 colorMath=49 = BG1 + OBJ + fondo, con BG2 en subpantalla.
MATH_FONDO = 0x20


def cgram_a_555(cgram: bytes) -> np.ndarray:
    return (np.frombuffer(cgram, '<u2') & 0x7FFF).astype(np.int32)


def pinta555(capas: list[tuple[int, np.ndarray, np.ndarray, np.ndarray]],
             c555: np.ndarray, fondo555: int
             ) -> tuple[np.ndarray, np.ndarray]:
    """Pinta por prioridad de modo 1 en BGR555.

    Devuelve (color555, capa_ganadora); capa_ganadora -1 = fondo.
    """
    mejor_rango = np.full((ALTO, ANCHO), -1, np.int32)
    rgb = np.full((ALTO, ANCHO), int(fondo555), np.int32)
    gana = np.full((ALTO, ANCHO), -1, np.int32)
    for num, indice, pal, pri in capas:
        rango = np.where(pri == 1, R_ALTO[num], R_BAJO[num])
        base = 4 if num == 2 else 16
        col = c555[np.broadcast_to(pal, indice.shape) * base + indice]
        m = (indice != 0) & (rango > mejor_rango)
        mejor_rango = np.where(m, rango, mejor_rango)
        rgb = np.where(m, col, rgb)
        gana = np.where(m, num, gana)
    return rgb, gana


def aplica_math(main555: np.ndarray, gana: np.ndarray, sub555: np.ndarray,
                sub_hay: np.ndarray, math: int, halve: bool,
                fixed5: int = 0) -> np.ndarray:
    if not math:
        return main555
    bits = np.where(gana == -1, MATH_FONDO, 1 << np.maximum(gana, 0))
    aplica = (math & bits) != 0
    otro = np.where(sub_hay, sub555, fixed5)
    h = np.where(sub_hay, 1 if halve else 0, 0)      # sin sub: half anulado
    r = np.minimum(((main555 & 31) + (otro & 31)) >> h, 31)
    g = np.minimum((((main555 >> 5) & 31) + ((otro >> 5) & 31)) >> h, 31)
    b = np.minimum((((main555 >> 10) & 31) + ((otro >> 10) & 31)) >> h, 31)
    res = r | (g << 5) | (b << 10)
    return np.where(aplica, res, main555)


def c555_a_rgb(w: np.ndarray) -> np.ndarray:
    r = (w & 31).astype(np.uint8)
    g = ((w >> 5) & 31).astype(np.uint8)
    b = ((w >> 10) & 31).astype(np.uint8)
    return np.stack([(r << 3) | (r >> 2), (g << 3) | (g >> 2),
                     (b << 3) | (b >> 2)], axis=-1)


def main() -> int:
    args = list(sys.argv[1:])
    pal2 = 7
    for a in list(args):
        if a.startswith('--pal2='):
            pal2 = int(a.split('=', 1)[1])
            args.remove(a)
    if not args:
        print(__doc__)
        return 1
    carpeta = Path(args[0])

    k_arg = None
    if len(args) > 1 and args[1].isdigit():
        k_arg = int(args[1])
    if k_arg is not None:
        candidatos = sorted(carpeta.glob(f'vram_k{k_arg}_f*.bin'))
    else:
        candidatos = sorted(carpeta.glob('vram_k*_f*.bin'))
    if not candidatos:
        print(f'no hay vram en {carpeta}')
        return 1
    vram_ruta = candidatos[0]
    vram = np.frombuffer(vram_ruta.read_bytes(), np.uint8)
    m = re.search(r'vram_k(\d+)', vram_ruta.name)
    k = k_arg if k_arg is not None else (int(m.group(1)) if m else 0)
    mframe = re.search(r'_f(\d+)', vram_ruta.name)
    frame_vram = int(mframe.group(1)) if mframe else -1

    cgram_ruta = carpeta / f'cgram_k{k}.bin'
    if not cgram_ruta.exists():
        alt = sorted(carpeta.glob('cgram*.bin'))
        if not alt:
            print(f'no hay cgram_k{k}.bin en {carpeta}')
            return 1
        cgram_ruta = alt[0]
    ppu_ruta = carpeta / f'ppu_k{k}.txt'
    if not ppu_ruta.exists():
        alt = sorted(carpeta.glob('ppu*.txt'))
        if not alt:
            print(f'no hay ppu_k{k}.txt en {carpeta}')
            return 1
        ppu_ruta = alt[0]
    ppu = leer_ppu(ppu_ruta)
    cgram = cgram_ruta.read_bytes()

    # captura: la de frame mas cercano al volcado
    capturas = []
    for ruta in carpeta.glob(f'k{k}_*.png'):
        mf = re.search(r'_f(\d+)', ruta.name)
        if mf:
            capturas.append((abs(int(mf.group(1)) - frame_vram), ruta))
    pantalla = None
    nombre_cap = 'NINGUNA'
    if capturas:
        capturas.sort()
        pantalla = np.array(Image.open(capturas[0][1]).convert('RGB'))
        nombre_cap = capturas[0][1].name

    colores = cgram_a_rgb(cgram)
    main_masc = int(ppu.get('ppu.mainScreenLayers', 0))
    activas = [(main_masc >> b) & 1 for b in range(4)]

    print(f'carpeta   {carpeta}')
    print(f'vram      {vram_ruta.name}  ({len(vram)} bytes, frame {frame_vram})')
    print(f'cgram     {cgram_ruta.name}')
    print(f'ppu       {ppu_ruta.name}  bgMode={ppu.get("ppu.bgMode")} '
          f'mainScreen={main_masc} subScreen={ppu.get("ppu.subScreenLayers")} '
          f'colorMath={ppu.get("ppu.colorMathEnabled", "?")}')
    print(f'captura   {nombre_cap}')

    # se busca el desplazamiento en la malla; medido en el titulo: dx=0, dy=+1
    c555 = cgram_a_555(cgram)
    fondo555 = int(c555[0])
    math = int(ppu.get('ppu.colorMathEnabled', 0) or 0)
    halve = bool(ppu.get('ppu.colorMathHalveResult', False))
    subs_masc = int(ppu.get('ppu.subScreenLayers', 0) or 0)
    subs_activas = [(subs_masc >> b) & 1 for b in range(4)]

    def pinta(dx_: int, dy_: int) -> np.ndarray:
        """Pantalla completa (main + color math) en RGB, para cotejar."""
        banda = BANDAS.get(k)
        m_band = np.zeros((ALTO, 1), bool)
        if banda:
            m_band[:banda['filas']] = True
        capas_m = [(c,) + lee_capa(vram, ppu, c, dx_, dy_, pal2)
                   for c in range(3) if activas[c]]
        if banda:
            # BG2 fuera de la pantalla principal en la banda (medido: con
            # su prioridad real en main, filas 0-6 dan 0/256).
            capas_m = [(c, np.where(m_band, 0, ind) if c == 1 else ind, pal, pri)
                       for (c, ind, pal, pri) in capas_m]
        m555, gana = pinta555(capas_m, c555, fondo555)
        if math and any(subs_activas):
            capas_s = []
            for c in range(3):
                if not subs_activas[c]:
                    continue
                ind, pal, pri = lee_capa(vram, ppu, c, dx_, dy_, pal2)
                if banda and c == 1:
                    # en la banda, BG2 sube con su propio scroll (HDMA del
                    # $210E): vscroll = 96 - dy para que py = y + 96
                    ppu_b = dict(ppu)
                    ppu_b['ppu.layers[1].vscroll'] = banda['vscroll_bg2'] - dy_
                    ind_b, pal_b, pri_b = lee_capa(vram, ppu_b, c, dx_, dy_, pal2)
                    ind = np.where(m_band, ind_b, ind)
                    pal = np.where(m_band, pal_b, pal)
                    pri = np.where(m_band, pri_b, pri)
                capas_s.append((c, ind, pal, pri))
            s555, sgana = pinta555(capas_s, c555, fondo555)
            m555 = aplica_math(m555, gana, s555, sgana != -1, math, halve)
        elif math:
            nada = np.zeros((ALTO, ANCHO), bool)
            m555 = aplica_math(m555, gana, m555, nada, math, halve)
        return c555_a_rgb(m555)

    mejor = (-1, 0, 1)
    if pantalla is not None:
        for dy in (-1, 0, 1):
            fila = []
            for dx in (-1, 0, 1):
                n = coteja(pinta(dx, dy), pantalla)
                fila.append(f'dx={dx:+d}: {n*100/NPX:5.2f}%')
                if n > mejor[0]:
                    mejor = (n, dx, dy)
            print(f'  dy={dy:+d}  ' + '  '.join(fila))
        print(f'mejor desplazamiento: dx={mejor[1]}, dy={mejor[2]}')

    dx, dy = mejor[1], mejor[2]
    capas = []
    for c in range(3):
        if not activas[c]:
            print(f'  BG{c + 1}: apagada en mainScreenLayers')
            continue
        indice, pal, pri = lee_capa(vram, ppu, c, dx, dy, pal2)
        capas.append((c, indice, pal, pri))
        base = 4 if c == 2 else 16
        rgb = colores[np.broadcast_to(pal, indice.shape) * base + indice]
        Image.fromarray(rgb).save(carpeta / f'capa{c + 1}_k{k}.png')
        usadas = sorted(set(int(x) for x in np.unique(pal)))
        if pantalla is not None:
            fondo = np.tile(colores[0], (ALTO, ANCHO, 1))
            solo = compone([(c, indice, pal, pri)], colores, fondo)
            print(f'  BG{c + 1}: paletas {usadas}  sola da '
                  f'{coteja(solo, pantalla)*100/NPX:5.1f} %')
        else:
            print(f'  BG{c + 1}: paletas {usadas}')
    if math:
        print(f'  color math {math} (bits: '
              f'{"BG1 " if math & 1 else ""}{"BG2 " if math & 2 else ""}'
              f'{"BG3 " if math & 4 else ""}{"BG4 " if math & 8 else ""}'
              f'{"OBJ " if math & 16 else ""}{"fondo" if math & 32 else ""})'
              f'{", mitad" if halve else ""}  subpantalla={subs_masc}')

    if not capas:
        print('ninguna capa activa: nada que pintar')
        return 1

    comp = pinta(dx, dy)
    Image.fromarray(comp).save(carpeta / f'comp_k{k}.png')
    if pantalla is None:
        print('sin captura: no se puede cotejar')
        return 1

    n = coteja(comp, pantalla)
    pct = n * 100 / NPX
    mal = (comp != pantalla).any(axis=2)
    print(f'  composicion final: {n}/{NPX} = {pct:5.2f} %  '
          f'(malos {int(mal.sum())}; si son ~mil, son los jugadores (OBJ))')
    diff = np.where(mal[:, :, None], np.uint8([255, 0, 0]), comp)
    Image.fromarray(diff).save(carpeta / f'diff_k{k}.png')

    if pct < 50.0:
        print('POR DEBAJO DEL 50 %: o los registros o el volcado no son el '
              'que parece. No sirve para portar.')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
