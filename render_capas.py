"""Renderiza BG2 y BG3 (capa por capa) y busca la ventana que encaje.

BG2: mode1 4bpp, tiles 16x16, chr $7000, mapa $2C00, 32x32.
BG3: mode1 2bpp, tiles 8x8, chr $5000, mapa $6800, 64x32.
"""
from pathlib import Path

import numpy as np
from PIL import Image

CPP = Path(r"R:\Documents\Mesen2\LuaScriptData\vram_diff")
SAL = Path(r"R:\Documents\Proyecto predeterminado\romtools\demo")
FR = 2750


def cgram():
    return np.frombuffer((CPP / f"cgram_f{FR:05d}.bin").read_bytes(), dtype="<u2")


def rgb_arr(cg):
    r = (cg & 31).astype(np.int32); g = ((cg >> 5) & 31).astype(np.int32)
    b = ((cg >> 10) & 31).astype(np.int32)
    return np.stack([np.minimum(255, r * 8 + r // 4),
                     np.minimum(255, g * 8 + g // 4),
                     np.minimum(255, b * 8 + b // 4)], axis=1).astype(np.uint8)


def t4(vram, base, t):
    off = base + t * 32
    out = np.zeros((8, 8), dtype=np.uint8)
    for y in range(8):
        p0 = int(vram[off + y * 2]); p1 = int(vram[off + y * 2 + 1])
        p2 = int(vram[off + 16 + y * 2]); p3 = int(vram[off + 16 + y * 2 + 1])
        for x in range(8):
            b = 7 - x
            out[y, x] = (((p0 >> b) & 1) | (((p1 >> b) & 1) << 1)
                         | (((p2 >> b) & 1) << 2) | (((p3 >> b) & 1) << 3))
    return out


def t2(vram, base, t):
    off = base + t * 16
    out = np.zeros((8, 8), dtype=np.uint8)
    for y in range(8):
        p0 = int(vram[off + y * 2]); p1 = int(vram[off + y * 2 + 1])
        for x in range(8):
            b = 7 - x
            out[y, x] = ((p0 >> b) & 1) | (((p1 >> b) & 1) << 1)
    return out


def render(vram, cg, mapa, ancho_tiles, alto_tiles, base_chr, bpp, grande):
    tw = 16 if grande else 8
    img = np.zeros((alto_tiles * tw, ancho_tiles * tw, 3), dtype=np.uint8)
    n = ancho_tiles * alto_tiles
    lo = vram[mapa * 2:mapa * 2 + n * 2:2].astype(np.int32)
    hi = vram[mapa * 2 + 1:mapa * 2 + n * 2:2].astype(np.int32)
    ent = lo | (hi << 8)
    for k in range(n):
        e = int(ent[k]); t, pal = e & 0x3FF, (e >> 10) & 7
        hf, vf = (e >> 14) & 1, (e >> 15) & 1
        px = np.zeros((tw, tw), dtype=np.uint8)
        if grande:
            # 16x16: cuadrantes t, t+1, t+16, t+17
            f = t2 if bpp == 2 else t4
            px[0:8, 0:8] = f(vram, base_chr * 2, t)
            px[0:8, 8:16] = f(vram, base_chr * 2, t + 1)
            px[8:16, 0:8] = f(vram, base_chr * 2, t + 16)
            px[8:16, 8:16] = f(vram, base_chr * 2, t + 17)
        else:
            px = t2(vram, base_chr * 2, t) if bpp == 2 else t4(vram, base_chr * 2, t)
        if hf:
            px = px[:, ::-1]
        if vf:
            px = px[::-1, :]
        ty, tx = divmod(k, ancho_tiles)
        img[ty * tw:ty * tw + tw, tx * tw:tx * tw + tw] = cg[pal * 16 + px]
    return img


def main():
    vram = np.frombuffer((CPP / f"vram_f{FR:05d}.bin").read_bytes(), dtype=np.uint8)
    cg = rgb_arr(cgram())
    real = np.asarray(Image.open(CPP / f"f{FR:05d}.png").convert("RGB"), dtype=np.int16)
    real = np.asarray(Image.fromarray(real.astype(np.uint8)).resize((256, 224), Image.NEAREST),
                      dtype=np.int16)

    casos = [
        ("bg2", 0x2C00, 32, 32, 0x7000, 4, True),
        ("bg3", 0x6800, 64, 32, 0x5000, 2, False),
        ("bg1_2bpp", 0x3000, 32, 32, 0x0000, 2, False),
    ]
    for nombre, mapa_, at, alt, chrb, bpp, grande in casos:
        img = render(vram, cg, mapa_, at, alt, chrb, bpp, grande)
        Image.fromarray(img).save(SAL / f"capa_{nombre}_{FR}.png")
        if img.shape[0] < 224 or img.shape[1] < 256:
            print(f"{nombre}: {img.shape} demasiado chico para comparar")
            continue
        mejor = None
        for oy in range(0, min(img.shape[0] - 224, 64) + 1):
            for ox in range(0, min(img.shape[1] - 256, 64) + 1):
                sub = img[oy:oy + 224, ox:ox + 256].astype(np.int16)
                d = int((np.abs(sub - real).sum(axis=2) > 24).sum())
                if mejor is None or d < mejor[0]:
                    mejor = (d, ox, oy)
        d, ox, oy = mejor
        print(f"{nombre}: mejor ventana ({ox},{oy}) -> {d} px distintos "
              f"({100 * d / (256 * 224):.1f} %)")


if __name__ == "__main__":
    main()
