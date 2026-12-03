#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""exporta_512.py - Renderiza el mapa completo 512x512 de SNES Modo 1 (BG1 + BG2 + Math).
Genera la textura completa del mundo de cada pista para evitar deformaciones por tileo.
"""
from __future__ import annotations

import sys
from pathlib import Path
import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

R_ALTO = {0: 9, 1: 8, 2: 11}
R_BAJO = {0: 6, 1: 5, 2: 1}
MATH_FONDO = 0x20

def leer_ppu(ruta: Path) -> dict:
    datos = {}
    for linea in ruta.read_text(encoding="utf-8", errors="replace").splitlines():
        partes = linea.split("=")
        if len(partes) != 2:
            continue
        clave = partes[0].strip()
        valor = partes[1].strip()
        if valor in ("true", "false"):
            datos[clave] = (valor == "true")
        else:
            try:
                datos[clave] = int(valor)
            except ValueError:
                datos[clave] = valor
    return datos

def cgram_a_555(cgram: bytes) -> np.ndarray:
    return (np.frombuffer(cgram, "<u2") & 0x7FFF).astype(np.int32)

def c555_a_rgb(w: np.ndarray) -> np.ndarray:
    r = (w & 31).astype(np.uint8)
    g = ((w >> 5) & 31).astype(np.uint8)
    b = ((w >> 10) & 31).astype(np.uint8)
    return np.stack([(r << 3) | (r >> 2), (g << 3) | (g >> 2), (b << 3) | (b >> 2)], axis=-1)

def lee_capa_geom(vram: np.ndarray, ppu: dict, capa: int, hscroll: int, vscroll: int, W: int, H: int):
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

    pxx = np.arange(W) + hscroll
    pyy = np.arange(H) + vscroll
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
    pal_t = (entr >> 10) & 7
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
    return indice, pal_t, pri_t

def pinta555_geom(capas, c555, fondo555, W, H):
    mejor_rango = np.full((H, W), -1, np.int32)
    rgb = np.full((H, W), int(fondo555), np.int32)
    gana = np.full((H, W), -1, np.int32)
    for num, indice, pal, pri in capas:
        rango = np.where(pri == 1, R_ALTO[num], R_BAJO[num])
        base = 4 if num == 2 else 16
        col = c555[np.broadcast_to(pal, indice.shape) * base + indice]
        m = (indice != 0) & (rango > mejor_rango)
        mejor_rango = np.where(m, rango, mejor_rango)
        rgb = np.where(m, col, rgb)
        gana = np.where(m, num, gana)
    return rgb, gana

def aplica_math(main555, gana, sub555, sub_hay, math, halve, fixed5=0):
    if not math:
        return main555
    bits = np.where(gana == -1, MATH_FONDO, 1 << np.maximum(gana, 0))
    aplica = (math & bits) != 0
    otro = np.where(sub_hay, sub555, fixed5)
    h = np.where(sub_hay, 1 if halve else 0, 0)
    r = np.minimum(((main555 & 31) + (otro & 31)) >> h, 31)
    g = np.minimum((((main555 >> 5) & 31) + ((otro >> 5) & 31)) >> h, 31)
    b = np.minimum((((main555 >> 10) & 31) + ((otro >> 10) & 31)) >> h, 31)
    res = r | (g << 5) | (b << 10)
    return np.where(aplica, res, main555)

def render_snes_pista(vram_path: Path, cgram_path: Path, ppu_path: Path, hscroll: int, vscroll: int, W: int = 512, H: int = 512) -> np.ndarray:
    vram = np.frombuffer(vram_path.read_bytes(), dtype=np.uint8)
    cgram = cgram_path.read_bytes()
    c555 = cgram_a_555(cgram)
    ppu = leer_ppu(ppu_path)

    main_layers = int(ppu.get("ppu.mainScreenLayers", 21))
    sub_layers = int(ppu.get("ppu.subScreenLayers", 0))
    math = int(ppu.get("ppu.colorMathEnabled", 0))
    halve = bool(ppu.get("ppu.colorMathHalveResult", False))
    fondo555 = c555[0]

    capas_m = []
    for c in range(3):
        if main_layers & (1 << c):
            ind, pal, pri = lee_capa_geom(vram, ppu, c, hscroll, vscroll, W, H)
            capas_m.append((c, ind, pal, pri))

    m555, gana = pinta555_geom(capas_m, c555, fondo555, W, H)

    if math and sub_layers:
        capas_s = []
        for c in range(3):
            if sub_layers & (1 << c):
                # Check if BG2 has independent scroll
                hs_s = int(ppu.get(f"ppu.layers[{c}].hscroll", hscroll))
                vs_s = int(ppu.get(f"ppu.layers[{c}].vscroll", vscroll))
                # When rendering 512x512 tilemap aligned to BG1, offset by BG2 relative scroll:
                hs_diff = hs_s - int(ppu.get("ppu.layers[0].hscroll", 128))
                vs_diff = vs_s - int(ppu.get("ppu.layers[0].vscroll", 128))
                ind, pal, pri = lee_capa_geom(vram, ppu, c, hscroll + hs_diff, vscroll + vs_diff, W, H)
                capas_s.append((c, ind, pal, pri))
        s555, sgana = pinta555_geom(capas_s, c555, fondo555, W, H)
        m555 = aplica_math(m555, gana, s555, sgana != -1, math, halve)

    return c555_a_rgb(m555)

if __name__ == "__main__":
    p_demo = Path(r"R:\Documents\Mesen2\LuaScriptData\spc_demo")
    rgb = render_snes_pista(p_demo / "vram_k0_f1860.bin", p_demo / "cgram_k0_f1860.bin", p_demo / "ppu_k0.txt", 0, 0, 512, 512)
    Image.fromarray(rgb).save(r"R:\Documents\Proyecto predeterminado\romtools\demo_512.png")
    print("demo_512.png saved successfully!")
