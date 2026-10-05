"""
ampliar.py - recortes ampliados de una captura para VER que son las lineas.

Numericamente salen cinco lineas blancas horizontales en y = 50, 81, 105, 166
y 208, en fracciones 0.00 / 0.196 / 0.348 / 0.734 / 1.00 de la altura de la
pista. Bajo una proyeccion de pinhole, las dos lineas de servicio tienen que
quedar SIMETRICAS respecto de la red, y 0.196 y 0.734 no lo estan. O no son
las lineas de servicio, o la proyeccion no es un pinhole.

Este scriptAmplia x4 la zona de la pista con una retícula cada 16 px para
identificar a la vista que linea es cual, y recorta cada candidata por
separado.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DIR = Path(r'K:\Documents\Mesen2\LuaScriptData\captura')
SALIDA = Path(r'K:\Documents\Proyecto predeterminado\romtools\salida')


def ampliar(img, factor, etiqueta, color_rejilla=(255, 0, 0)):
    H, W = img.shape[:2]
    grande = Image.fromarray(img).resize((W * factor, H * factor), Image.NEAREST)
    d = ImageDraw.Draw(grande)
    for x in range(0, W, 16):
        d.line([(x * factor, 0), (x * factor, H * factor)], fill=color_rejilla)
        d.text((x * factor + 1, 1), str(x), fill=(255, 0, 0))
    for y in range(0, H, 16):
        d.line([(0, y * factor), (W * factor, y * factor)], fill=color_rejilla)
        d.text((1, y * factor + 1), str(y), fill=(255, 0, 0))
    d.text((2, H * factor - 12), etiqueta, fill=(255, 0, 0))
    return grande


def main():
    SALIDA.mkdir(exist_ok=True)
    marco = int(sys.argv[1]) if len(sys.argv) > 1 else 3500
    img = np.asarray(Image.open(DIR / f'f{marco}.png').convert('RGB'))

    # la pista entera, de y=40 a y=215
    crop = img[40:216, :]
    g = ampliar(crop, 4, f'f{marco}: y 40-215 (la fila 0 de esto es y=40), x4')
    g.save(SALIDA / 'pista_x4.png')

    # cada linea candidata, con margen
    for y in (50, 81, 105, 166, 208):
        y0, y1 = max(0, y - 9), min(img.shape[0], y + 10)
        c = img[y0:y1, :]
        gg = ampliar(c, 6, f'f{marco}: y {y0}-{y1} (linea en y={y}), x6')
        gg.save(SALIDA / f'linea_y{y}.png')
        print(f'  {SALIDA / f"linea_y{y}.png"}  (y {y0}-{y1})')

    print(f'  {SALIDA / "pista_x4.png"}')

    # los laterales vistos de canto: columnas 0-40 y 216-256
    for nombre, x0, x1 in (('lat_izq', 0, 44), ('lat_der', 212, 256)):
        c = img[40:216, x0:x1]
        gg = ampliar(c, 6, f'{nombre}: y 40-215, x {x0}-{x1}, x6')
        gg.save(SALIDA / f'{nombre}.png')
        print(f'  {SALIDA / f"{nombre}.png"}')

    print()
    print('=== resumen numerico de los laterales, fila a fila ===')
    r, g_, b = img[:, :, 0].astype(int), img[:, :, 1].astype(int), img[:, :, 2].astype(int)
    blanco = (r >= 250) & (g_ >= 250) & (b >= 250)
    print(f'{"y":>4} {"lineas blancas verticales (x, largo)":<50}')
    for y in range(46, 212, 6):
        xs = np.nonzero(blanco[y])[0]
        tir = []
        if len(xs):
            ini = prev = xs[0]
            for x in xs[1:]:
                if x != prev + 1:
                    tir.append((ini, prev))
                    ini = x
                prev = x
            tir.append((ini, prev))
        txt = ' '.join(f'{a}({b2 - a + 1})' for a, b2 in tir)
        print(f'{y:>4} {txt:<50}')


if __name__ == '__main__':
    main()
