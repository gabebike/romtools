# hoja_contactos.py - Renderiza TODOS los tiles del VRAM como hoja.
# Dos interpretaciones: 4bpp (32 B, 2048 tiles -> 64x32) y 2bpp (16 B,
# 4096 tiles -> 128x32), paleta 0 de CGRAM (color0 = transparente).
from pathlib import Path
import numpy as np

c = Path(r"K:\Documents\Mesen2\LuaScriptData\fuerza_llam9")
out = Path(r"K:\Documents\Proyecto predeterminado\romtools\salidas")
out.mkdir(exist_ok=True)
llam = np.frombuffer((c / "vram_llam.bin").read_bytes(), dtype=np.uint8)
pal = np.frombuffer((c / "pal_llam.bin").read_bytes(), dtype=np.uint8)


def color(i):
    v = int(pal[i * 2]) | (int(pal[i * 2 + 1]) << 8)
    return ((v & 31) * 8, ((v >> 5) & 31) * 8, ((v >> 10) & 31) * 8)


def hoja(stride, ancho_tiles, nombre):
    n = len(llam) // stride
    alto_tiles = n // ancho_tiles
    img = np.zeros((alto_tiles * 8, ancho_tiles * 8, 4), dtype=np.uint8)
    for t in range(n):
        off = t * stride
        fil, col = divmod(t, ancho_tiles)
        if stride == 32:
            p01 = llam[off:off + 16]
            p23 = llam[off + 16:off + 32]
        else:
            p01 = llam[off:off + 16]
            p23 = None
        for y in range(8):
            if y * 2 + 1 >= len(p01):
                break
            lo, hi = int(p01[y * 2]), int(p01[y * 2 + 1])
            if p23 is not None and y * 2 + 1 < len(p23):
                lo2, hi2 = int(p23[y * 2]), int(p23[y * 2 + 1])
            else:
                lo2 = hi2 = 0
            for x in range(8):
                bit = 7 - x
                p = (((lo >> bit) & 1) | (((hi >> bit) & 1) << 1)
                     | (((lo2 >> bit) & 1) << 2) | (((hi2 >> bit) & 1) << 3))
                if p:
                    img[fil * 8 + y, col * 8 + x, :3] = color(p)
                    img[fil * 8 + y, col * 8 + x, 3] = 255
    try:
        from PIL import Image
        im = Image.fromarray(img, "RGBA")
        # fondo claro para ver el alpha
        fondo = Image.new("RGBA", im.size, (30, 40, 60, 255))
        fondo.alpha_composite(im)
        esc = 2 if ancho_tiles <= 64 else 1
        fondo.resize((im.width * esc, im.height * esc), Image.NEAREST).save(
            out / nombre)
        print("PNG ->", out / nombre, img.shape)
    except Exception as e:
        print("PNG:", e)


hoja(32, 64, "tiles_4bpp.png")
hoja(16, 128, "tiles_2bpp.png")
