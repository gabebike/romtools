# -*- coding: utf-8 -*-
"""render_mapa_vram.py - Renderiza el tilemap 0xD000 de un volcado de VRAM
para VER que contiene (no suponer donde vive la banda de llamada).

Uso: python render_mapa_vram.py vram0.bin [salida.png]
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE_MAPA = 0xD000
BASE_TILE_2BPP = 0xA000   # donde estan los tiles 2bpp del HUD (render_llam)


def cgram_rgb(pal_bytes, i):
    v = int(pal_bytes[i * 2]) | (int(pal_bytes[i * 2 + 1]) << 8)
    def c(x):
        return ((x & 31) << 3) | ((x & 31) >> 2)
    return np.array([c(v), c(v >> 5), c(v >> 10)], dtype=np.uint8)


def tile_2bpp(vram, off):
    b = vram[off:off + 16]
    idx = np.zeros((8, 8), dtype=np.uint8)
    for y in range(8):
        lo, hi = int(b[y * 2]), int(b[y * 2 + 1])
        for x in range(8):
            bit = 7 - x
            idx[y, x] = ((lo >> bit) & 1) | (((hi >> bit) & 1) << 1)
    return idx


def tile_4bpp(vram, off):
    b = vram[off:off + 32]
    idx = np.zeros((8, 8), dtype=np.uint8)
    for y in range(8):
        lo, hi = int(b[y * 2]), int(b[y * 2 + 1])
        lo2, hi2 = int(b[16 + y * 2]), int(b[16 + y * 2 + 1])
        for x in range(8):
            bit = 7 - x
            idx[y, x] = (((lo >> bit) & 1) | (((hi >> bit) & 1) << 1)
                         | (((lo2 >> bit) & 1) << 2) | (((hi2 >> bit) & 1) << 3))
    return idx


def main():
    vram_path = Path(sys.argv[1])
    out_path = Path(sys.argv[2]) if len(sys.argv) > 2 else vram_path.with_suffix(".png")
    vram = np.frombuffer(vram_path.read_bytes(), dtype=np.uint8)
    cgram = None
    cgram_path = vram_path.parent / "cgram0.bin"
    if cgram_path.exists():
        cgram = np.frombuffer(cgram_path.read_bytes(), dtype=np.uint8)

    # dos versiones: 2bpp y 4bpp, para ver cual casa
    for nombre, bpp in (("2bpp", 2), ("4bpp", 4)):
        img = np.zeros((32 * 8, 32 * 8, 3), dtype=np.uint8)
        for fy in range(32):
            for fx in range(32):
                off = BASE_MAPA + fy * 64 + fx * 2
                t = int(vram[off])
                a = int(vram[off + 1])
                tile = t | ((a & 3) << 8)
                pal = a & 7
                if bpp == 2:
                    idx = tile_2bpp(vram, BASE_TILE_2BPP + (tile % 512) * 16)
                else:
                    idx = tile_4bpp(vram, tile * 32)
                px = np.zeros((8, 8, 3), dtype=np.uint8)
                if cgram is not None:
                    for p in (1, 2, 3, 4, 5, 6, 7):
                        px[idx == p] = cgram_rgb(cgram, pal * 16 + p)
                    px[idx == 0] = np.array([20, 20, 40], dtype=np.uint8)
                img[fy * 8:fy * 8 + 8, fx * 8:fx * 8 + 8] = px
        Image.fromarray(img).resize((512, 512), Image.NEAREST).save(
            out_path.with_name(out_path.stem + f"_{nombre}.png"))
        print(f"guardado {out_path.stem}_{nombre}.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
