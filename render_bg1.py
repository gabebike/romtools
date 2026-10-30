"""Renderiza BG1 (la cancha) desde VRAM+CGRAM como lo hace la PPU y compara.

Config medida en estado_ppu (F2750):
    bgMode=1  BG1: chr $0000, tilemap $3000, 64x64, scroll (128,128), 8x8
Reglas SNES:
    entrada = tile(10b) | pal(3b)<<10 | prio<<13 | hflip<<14 | vflip<<15
    pixel = (x+hscroll)&7 ; tx = ((x+hscroll)>>3)&63
"""
from pathlib import Path

import numpy as np
from PIL import Image

CPP = Path(r"K:\Documents\Mesen2\LuaScriptData\vram_diff")
SAL = Path(r"K:\Documents\Proyecto predeterminado\romtools\demo")
FR = 2750

CHR = 0x0000      # palabra
MAP = 0x3000      # palabra
HS, VS = 128, 128
W, H = 256, 224


def cgram(fr):
    return np.frombuffer((CPP / f"cgram_f{fr:05d}.bin").read_bytes(), dtype="<u2")


def tile_px(vram, base, idx):
    off = base + idx * 32
    out = np.zeros((8, 8), dtype=np.uint8)
    for y in range(8):
        p0, p1 = int(vram[off + y * 2]), int(vram[off + y * 2 + 1])
        p2, p3 = int(vram[off + 16 + y * 2]), int(vram[off + 16 + y * 2 + 1])
        for x in range(8):
            b = 7 - x
            out[y, x] = (((p0 >> b) & 1) | (((p1 >> b) & 1) << 1)
                         | (((p2 >> b) & 1) << 2) | (((p3 >> b) & 1) << 3))
    return out


def rgb(c):
    r, g, b = c & 31, (c >> 5) & 31, (c >> 10) & 31
    return (min(255, r * 8 + r // 4), min(255, g * 8 + g // 4), min(255, b * 8 + b // 4))


def main():
    SAL.mkdir(parents=True, exist_ok=True)
    vram = np.frombuffer((CPP / f"vram_f{FR:05d}.bin").read_bytes(), dtype=np.uint8)
    cg = cgram(FR)
    base = CHR * 2
    mapa = MAP * 2

    cache = {}
    img = np.zeros((H, W, 3), dtype=np.uint8)
    for y in range(H):
        sy = y + VS
        ty = (sy >> 3) & 63
        for x in range(W):
            sx = x + HS
            tx = (sx >> 3) & 63
            e = int(vram[mapa + (ty * 64 + tx) * 2]) | (int(vram[mapa + (ty * 64 + tx) * 2 + 1]) << 8)
            t = e & 0x3FF
            pal = (e >> 10) & 7
            hf, vf = (e >> 14) & 1, (e >> 15) & 1
            py, px = sy & 7, sx & 7
            if hf:
                px = 7 - px
            if vf:
                py = 7 - py
            k = (t, pal)
            if k not in cache:
                cache[k] = tile_px(vram, base, t)
            c = int(cache[k][py, px])
            img[y, x] = rgb(int(cg[pal * 16 + c]))

    Image.fromarray(img).save(SAL / f"bg1_render_f{FR}.png")

    # comparacion con el frame real
    real = np.asarray(Image.open(CPP / f"f{FR:05d}.png").convert("RGB"), dtype=np.int16)
    if real.shape[:2] != (H, W):
        real = np.asarray(Image.fromarray(real.astype(np.uint8)).resize((W, H), Image.NEAREST),
                          dtype=np.int16)
    dif = (np.abs(img.astype(np.int16) - real).sum(axis=2) > 24)
    print(f"BG1 render {SAL / f'bg1_render_f{FR}.png'}")
    print(f"pixeles distintos contra el frame real: {dif.sum()} de {W*H} "
          f"({100 * dif.sum() / (W * H):.1f} %)")
    ys = np.nonzero(dif.any(axis=1))[0]
    if len(ys):
        print(f"filas con diferencia: {ys.min()}..{ys.max()}")
    # columnas de cada zona
    for y0 in range(0, H, 32):
        band = dif[y0:y0 + 32]
        print(f"  y {y0:3d}..{y0+31:3d}: {band.sum():5d} px distintos")


if __name__ == "__main__":
    main()
