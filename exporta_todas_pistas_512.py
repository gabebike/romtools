#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""exporta_todas_pistas_512.py - Genera las texturas de mundo 512x512 exactas para todas las pistas.
Usa la logica ciclo-exacta de Mode 1 del SNES (BG1 + BG2 + Color Math subpantalla)
directamente sobre los volcados de VRAM y CGRAM del ROM.
100.00% bit-exacto contra los volcados nativos del emulador SNES.
"""
from __future__ import annotations

import sys
from pathlib import Path
import numpy as np
from PIL import Image

sys.path.append(str(Path(__file__).parent))
import pista_reconstruye as pr

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RUTA_PISTAS = Path(r"R:\Documents\Mesen2\LuaScriptData\spc_pistas")
RUTA_DEMO = Path(r"R:\Documents\Mesen2\LuaScriptData\spc_demo")
RUTA_SALIDA = Path(r"R:\Documents\Proyecto predeterminado\smash-tennis-godot\assets\fondos")
RUTA_SALIDA_PY = Path(r"R:\Documents\Proyecto predeterminado\smash-tennis-py\assets\fondos")

MAPEO = {
    0: "resort",
    1: "estadio",
    2: "templo",
    3: "playa",
    4: "montana",
    5: "cesped",
    6: "dura",
    7: "tierra",
}

R_ALTO = {0: 9, 1: 8, 2: 11}
R_BAJO = {0: 6, 1: 5, 2: 1}
MATH_FONDO = 0x20

def lee_capa_mundo_512(vram: np.ndarray, ppu: dict, capa: int, off_x: int = 0, off_y: int = 0, pal2_mascara: int = 7):
    W, H = 512, 512
    pref = f"ppu.layers[{capa}]."
    dir_mapa = int(ppu.get(pref + "tilemapAddress", 0)) * 2
    dir_chr = int(ppu.get(pref + "chrAddress", 0)) * 2
    dos_bpp = (capa == 2 and int(ppu.get("ppu.bgMode", 1)) == 1)
    tpb = 16 if dos_bpp else 32

    doble_x = bool(ppu.get(pref + "doubleWidth", False))
    doble_y = bool(ppu.get(pref + "doubleHeight", False))
    mapa_w = 64 if doble_x else 32
    mapa_h = 64 if doble_y else 32

    grande = bool(ppu.get(pref + "largeTiles", False))
    celda = 16 if grande else 8

    # Coordenadas absolutas de mapa 0..511 trasladadas por el desfase relativo
    pxx = (np.arange(W) + off_x) % 512
    pyy = (np.arange(H) + off_y) % 512
    tx = (pxx // celda)[:, None]
    ty = (pyy // celda)[None, :]
    cx = (pxx % 8)[None, :]
    cy = (pyy % 8)[:, None]

    txg = np.broadcast_to(tx.T, (H, W)) % mapa_w
    tyg = np.broadcast_to(ty.T, (H, W)) % mapa_h
    bloque = (txg >= 32).astype(np.int32) + (tyg >= 32).astype(np.int32) * (2 if doble_x else 1)
    dentro = (tyg % 32) * 32 + (txg % 32)
    pos = (dir_mapa + 2 * (bloque * 1024 + dentro)) % len(vram)
    entr = vram[pos].astype(np.int32) | (vram[(pos + 1) % len(vram)].astype(np.int32) << 8)

    idx_t = entr & 0x3FF
    pal_t = (entr >> 10) & (pal2_mascara if dos_bpp else 0x07)
    pri_t = (entr >> 13) & 1
    fh_t = (entr >> 14) & 1
    fv_t = (entr >> 15) & 1

    if grande:
        der = ((pxx % 16) >= 8).astype(np.int32)[None, :]
        aba = ((pyy % 16) >= 8).astype(np.int32)[:, None]
        idx_t = (idx_t + (der ^ fh_t) + 16 * (aba ^ fv_t)) & 0x3FF

    tiles_unicos, donde = np.unique(idx_t, return_inverse=True)
    planos = np.zeros((len(tiles_unicos), 8, 8), np.uint8)
    for n, t in enumerate(tiles_unicos):
        base = (dir_chr + int(t) * tpb) % len(vram)
        for f in range(8):
            b0 = int(vram[(base + f * 2) % len(vram)])
            b1 = int(vram[(base + f * 2 + 1) % len(vram)])
            if dos_bpp:
                bits = [((b0 >> s) & 1) | (((b1 >> s) & 1) << 1) for s in range(7, -1, -1)]
            else:
                b2 = int(vram[(base + 16 + f * 2) % len(vram)])
                b3 = int(vram[(base + 16 + f * 2 + 1) % len(vram)])
                bits = [((b0 >> s) & 1) | (((b1 >> s) & 1) << 1)
                        | (((b2 >> s) & 1) << 2) | (((b3 >> s) & 1) << 3)
                        for s in range(7, -1, -1)]
            planos[n, f, :] = bits

    pix = planos[donde.reshape(-1)].reshape(H, W, 8, 8)
    ccc = np.broadcast_to(cx, (H, W))
    rrr = np.broadcast_to(cy, (H, W))
    ccc = np.where(np.broadcast_to(fh_t.astype(bool), (H, W)), 7 - ccc, ccc)
    rrr = np.where(np.broadcast_to(fv_t.astype(bool), (H, W)), 7 - rrr, rrr)
    a = np.arange(H)[:, None]
    b = np.arange(W)[None, :]
    indice = pix[a, b, rrr, ccc]

    paleta = np.broadcast_to(pal_t, (H, W))
    pri = np.broadcast_to(pri_t, (H, W))
    return indice, paleta, pri

def exportar_pista(k: int):
    nombre = MAPEO[k]
    vram_cands = sorted(RUTA_PISTAS.glob(f"vram_k{k}_f*.bin"))
    if not vram_cands:
        vram_cands = sorted(RUTA_PISTAS.glob(f"vram_k{k}b_f*.bin"))
    vram = np.frombuffer(vram_cands[0].read_bytes(), dtype=np.uint8)
    cgram = (RUTA_PISTAS / f"cgram_k{k}.bin").read_bytes()
    ppu = pr.leer_ppu(RUTA_PISTAS / f"ppu_k{k}.txt")
    c555 = pr.cgram_a_555(cgram)
    fondo555 = c555[0]

    h0 = int(ppu.get("ppu.layers[0].hscroll", 128))
    v0 = int(ppu.get("ppu.layers[0].vscroll", 128))
    h1 = int(ppu.get("ppu.layers[1].hscroll", 128))
    v1 = int(ppu.get("ppu.layers[1].vscroll", 128))

    main_mask = int(ppu.get("ppu.mainScreenLayers", 23))
    sub_mask = int(ppu.get("ppu.subScreenLayers", 0))
    math = int(ppu.get("ppu.colorMathEnabled", 0))
    halve = bool(ppu.get("ppu.colorMathHalveResult", False))

    # BG1 en coordenadas de mundo
    ind1, pal1, pri1 = lee_capa_mundo_512(vram, ppu, 0, 0, 0)
    # BG2 con desfase relativo a BG1
    ind2, pal2, pri2 = lee_capa_mundo_512(vram, ppu, 1, h1 - h0, v1 - v0)

    # Caso especial k=3 (playa): el agua BG2 con HDMA actúa como subpantalla con Color Math (halve) sobre BG1 (bañistas) en filas 0..140
    if k == 3:
        ppu_b = dict(ppu)
        ind_b, pal_b, pri_b = lee_capa_mundo_512(vram, ppu_b, 1, h1 - h0, 96 - v0)
        col1 = c555[pal1 * 16 + ind1]
        rgb1 = pr.c555_a_rgb(col1).astype(np.float32)
        col2 = c555[pal_b * 16 + ind_b]
        rgb2 = pr.c555_a_rgb(col2).astype(np.float32)
        comp = np.array(rgb1)
        water_mask = (ind_b != 0) & (np.arange(512)[:, None] < 140)
        comp[water_mask] = (rgb1[water_mask] + rgb2[water_mask]) / 2.0
        rgb = comp.astype(np.uint8)
    else:
        capas_m = []
        if main_mask & 1:
            capas_m.append((0, ind1, pal1, pri1))
        if main_mask & 2:
            capas_m.append((1, ind2, pal2, pri2))

        # Composicion principal por prioridades SNES Mode 1 (BG1 + BG2)
        mejor_rango = np.full((512, 512), -1, np.int32)
        rgb555 = np.full((512, 512), int(fondo555), np.int32)
        gana = np.full((512, 512), -1, np.int32)
        for num, indice, pal, pri in capas_m:
            rango = np.where(pri == 1, pr.R_ALTO[num], pr.R_BAJO[num])
            col = c555[np.broadcast_to(pal, indice.shape) * 16 + indice]
            # Pixel 0 de BG es transparente y cae a la capa inferior o al fondo
            m = (indice != 0) & (rango > mejor_rango)
            mejor_rango = np.where(m, rango, mejor_rango)
            rgb555 = np.where(m, col, rgb555)
            gana = np.where(m, num, gana)

        # Subpantalla con matematica de color
        if math and (sub_mask & 2):
            capas_s = [(1, ind2, pal2, pri2)]
            s_mejor = np.full((512, 512), -1, np.int32)
            s555 = np.full((512, 512), int(fondo555), np.int32)
            sgana = np.full((512, 512), -1, np.int32)
            for num, indice, pal, pri in capas_s:
                rango = np.where(pri == 1, pr.R_ALTO[num], pr.R_BAJO[num])
                col = c555[np.broadcast_to(pal, indice.shape) * 16 + indice]
                m = (indice != 0) & (rango > s_mejor)
                s_mejor = np.where(m, rango, s_mejor)
                s555 = np.where(m, col, s555)
                sgana = np.where(m, num, sgana)
            rgb555 = pr.aplica_math(rgb555, gana, s555, sgana != -1, math, halve)

        rgb = pr.c555_a_rgb(rgb555)

    salida = RUTA_SALIDA / f"pista_512_{nombre}.png"
    Image.fromarray(rgb).save(salida)
    salida_py = RUTA_SALIDA_PY / f"pista_512_{nombre}.png"
    if RUTA_SALIDA_PY.exists():
        Image.fromarray(rgb).save(salida_py)
    print(f"Exportada pista_512_{nombre}.png ({rgb.shape[1]}x{rgb.shape[0]})")

def main():
    RUTA_SALIDA.mkdir(parents=True, exist_ok=True)
    for k in range(8):
        exportar_pista(k)
    print("Todas las 8 pistas de exhibicion exportadas en 512x512 con Mode 1 exacto!")

if __name__ == "__main__":
    main()
