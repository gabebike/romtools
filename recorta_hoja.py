# recorta_hoja.py - Recorta la hoja de fuente por rangos de tiles con
# rejilla y numeracion, para identificar a ojo que glifos hay donde.
# Hoja: 128 tiles/fila (1024 px), tile N en (N%128, N//128).
from pathlib import Path
from PIL import Image, ImageDraw

HOJA = Path(r"K:\Documents\Proyecto predeterminado\romtools\salidas\font_2bpp_paleta0.png")
OUT = Path(r"K:\Documents\Proyecto predeterminado\romtools\salidas")


def recorta(t0, t1, fila_h=8, esc=3, nombre=None):
    """Recorta tiles t0..t1 (linea continua) como tira horizontal."""
    im = Image.open(HOJA).convert("RGB")
    ncols = im.width // 8
    y0 = (t0 // ncols) * 8
    c0 = t0 % ncols
    n = t1 - t0 + 1
    strip = im.crop((c0 * 8, y0, (c0 + n) * 8, y0 + fila_h))
    strip = strip.resize((strip.width * esc, strip.height * esc), Image.NEAREST)
    d = ImageDraw.Draw(strip)
    for k in range(n + 1):
        d.line([(k * 8 * esc, 0), (k * 8 * esc, strip.height)], fill=(255, 0, 0))
    d.line([(0, 0), (strip.width, 0)], fill=(255, 0, 0))
    # numeracion de tile debajo
    alto = strip.height + 12
    lienzo = Image.new("RGB", (strip.width, alto), (0, 0, 0))
    lienzo.paste(strip, (0, 0))
    d2 = ImageDraw.Draw(lienzo)
    for k in range(n):
        d2.text((k * 8 * esc + 2, strip.height + 1), str(t0 + k), fill=(0, 255, 0))
    nombre = nombre or ("hoja_%04d_%04d.png" % (t0, t1))
    lienzo.save(OUT / nombre)
    print("->", OUT / nombre, "tiles", t0, "..", t1)


if __name__ == "__main__":
    # fila 0 completa (tiles 0..127) para orientarse
    recorta(0, 63, esc=2, nombre="hoja_fila0_0_63.png")
    recorta(64, 127, esc=2, nombre="hoja_fila0_64_127.png")
