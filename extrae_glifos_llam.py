# extrae_glifos_llam.py - Extrae los glifos de FINAL SET desde VRAM.
#
# Mapa de la capa HUD en byte 0xD000 (word 0x6800), 32 celdas/fila:
#  fila 22 = 0xD580.., fila 23 = 0xD5C0.., fila 24 = 0xD600.. (subrayado)
#  texto en cols 8..23 (x 64..191) -> clusters 0xD590/0xD5D0/0xD610.
# Decodifica tiles 4bpp + paleta CGRAM por atributo -> PNG del texto.
from pathlib import Path
import numpy as np

c = Path(r"K:\Documents\Mesen2\LuaScriptData\fuerza_llam9")
out = Path(r"K:\Documents\Proyecto predeterminado\romtools\salidas")
out.mkdir(exist_ok=True)


def load(n):
    return np.frombuffer((c / n).read_bytes(), dtype=np.uint8)


llam, pre = load("vram_llam.bin"), load("vram_pre.bin")
pal = load("pal_llam.bin")


def color(i):
    """i = indice de CGRAM 0..255 -> RGB 8 bits"""
    v = int(pal[i * 2]) | (int(pal[i * 2 + 1]) << 8)
    r = (v & 31) * 8
    g = ((v >> 5) & 31) * 8
    b = ((v >> 10) & 31) * 8
    return r, g, b


def tile_img(vram, idx, paleta, base=0, bpp4=True):
    """tile SNES: 4bpp = 32 B (planos 0-1 en 0..15, planos 2-3 en 16..31);
    2bpp = 16 B (planos 0-1).  Devuelve (8,8) RGB con CGRAM[pal*16+p]."""
    if bpp4:
        b = vram[base + idx * 32:base + idx * 32 + 32]
        p01 = b[0:16]
        p23 = b[16:32]
    else:
        b = vram[base + idx * 16:base + idx * 16 + 16]
        p01 = b
        p23 = None
    img = np.zeros((8, 8, 3), dtype=np.uint8)
    for y in range(8):
        lo = int(p01[y * 2])
        hi = int(p01[y * 2 + 1])
        if p23 is not None:
            lo2 = int(p23[y * 2])
            hi2 = int(p23[y * 2 + 1])
        else:
            lo2 = hi2 = 0
        for x in range(8):
            bit = 7 - x
            p = (((lo >> bit) & 1) | (((hi >> bit) & 1) << 1)
                 | (((lo2 >> bit) & 1) << 2) | (((hi2 >> bit) & 1) << 3))
            if p == 0:
                img[y, x] = (0, 0, 0)
            else:
                img[y, x] = color(paleta * 16 + p)
    return img


def muestra_mapa(vram, base, fila, cols, etiqueta):
    print(f"-- {etiqueta}: fila {fila} cols {cols[0]}..{cols[-1]}")
    salida = []
    for col in cols:
        off = base + fila * 64 + col * 2
        t = int(vram[off])
        a = int(vram[off + 1])
        paleta = (a >> 2) & 7
        salida.append((t, a, paleta))
        print(f"   col{col:2d}: tile={t:3d} attr={a:02X} pal={paleta} "
              f"{'HFLIP' if a & 0x40 else ''} {'VFLIP' if a & 0x80 else ''}")
    return salida


cols = list(range(8, 24))
c22 = muestra_mapa(llam, 0xD000, 22, cols, "LLAM fila22")
c23 = muestra_mapa(llam, 0xD000, 23, cols, "LLAM fila23")
c24 = muestra_mapa(llam, 0xD000, 24, cols, "LLAM fila24 (subrayado)")
c22p = muestra_mapa(pre, 0xD000, 22, cols, "PRE fila22")

# Render del texto: 16 cols x 2 filas (+ subrayado)
alto = 3
render = np.zeros((alto * 8, len(cols) * 8, 3), dtype=np.uint8)
for fy, celdas in enumerate((c22, c23, c24)):
    for i, (t, a, paln) in enumerate(celdas):
        g = tile_img(llam, t, paln)
        if a & 0x40:
            g = g[:, ::-1]
        if a & 0x80:
            g = g[::-1]
        render[fy * 8:fy * 8 + 8, i * 8:i * 8 + 8] = g

try:
    from PIL import Image
    Image.fromarray(render).resize((render.shape[1] * 4, render.shape[0] * 4),
                                   Image.NEAREST).save(out / "llam_texto_vram.png")
    print("PNG ->", out / "llam_texto_vram.png")
except Exception as e:
    print("PNG:", e)

# arte ASCII de la parte alta (fila 22+23)
print("-- arte ASCII (fila22 + fila23), 1..3 = pares de planos")
for fy, celdas in enumerate((c22, c23)):
    for y in range(8):
        lin = ""
        for (t, a, paln) in celdas:
            p01 = llam[t * 32:t * 32 + 16]
            p23 = llam[t * 32 + 16:t * 32 + 32]
            lo, hi = int(p01[y * 2]), int(p01[y * 2 + 1])
            lo2, hi2 = int(p23[y * 2]), int(p23[y * 2 + 1])
            for x in range(8):
                bit = 7 - x
                p = (((lo >> bit) & 1) | (((hi >> bit) & 1) << 1)
                     | (((lo2 >> bit) & 1) << 2) | (((hi2 >> bit) & 1) << 3))
                lin += " .#@X"[p if p < 4 else 3]
        print("  " + lin)
