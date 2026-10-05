"""
dentro.py - un recorte de lo que hay ENTRE los laterales, para contar de verdad
cuantas lineas de juego hay y donde.

Numericamente salen blancos horizontales en manyas: y=57, 64, 69, 77-82, la
red en 105, y 142-144, 149-151, 154, 162-167. No esta claro cuales son lineas
de juego y cuales son los bordes de las franjas de césped. Este recorte de
solo lo que hay entre los laterales, ampliado, lo deja claro a la vista.

Ademas dibuja encima, en rojo, las filas donde el blanco cruza de un lateral
al otro, para no depender de mirar.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DIR = Path(r'K:\Documents\Mesen2\LuaScriptData\captura')
SALIDA = Path(r'K:\Documents\Proyecto predeterminado\romtools\salida')

# laterales medidos fila a fila (mediana de 60 capturas)
# y: (x_izq, x_der)
LAT = {
    50: (31, 224), 60: (30, 225), 70: (29, 226), 80: (28, 227),
    90: (27, 228), 100: (26, 229), 110: (25, 230), 120: (24, 231),
    130: (23, 232), 140: (22, 233), 150: (21, 234), 160: (20, 235),
    170: (19, 236), 180: (18, 237), 190: (17, 238), 200: (16, 239),
    207: (16, 239),
}


def main():
    SALIDA.mkdir(exist_ok=True)
    marco = int(sys.argv[1]) if len(sys.argv) > 1 else 3500
    img = np.asarray(Image.open(DIR / f'f{marco}.png').convert('RGB'))
    H, W = img.shape[:2]
    r, g, b = (img[:, :, i].astype(int) for i in range(3))
    blanco = (r >= 250) & (g >= 250) & (b >= 250)

    def laterales(y):
        if y in LAT:
            return LAT[y]
        ks = sorted(LAT)
        for a, bb in zip(ks, ks[1:]):
            if a <= y <= bb:
                t = (y - a) / (bb - a)
                return (LAT[a][0] + (LAT[bb][0] - LAT[a][0]) * t,
                        LAT[a][1] + (LAT[bb][1] - LAT[a][1]) * t)
        return LAT[ks[0]] if y < ks[0] else LAT[ks[-1]]

    y0, y1 = 45, 213
    x0, x1 = 12, 244
    crop = img[y0:y1, x0:x1]
    f = 3
    grande = Image.fromarray(crop).resize(((x1 - x0) * f, (y1 - y0) * f),
                                          Image.NEAREST)
    d = ImageDraw.Draw(grande)

    # marcar las filas que cruzan de lateral a lateral
    for y in range(y0, y1):
        li, ld = laterales(y)
        dentro = blanco[y, int(np.ceil(li)):int(np.floor(ld))]
        if dentro.size and dentro.all():
            d.line([(0, (y - y0) * f), ((x1 - x0) * f, (y - y0) * f)],
                   fill=(255, 0, 0))
            d.text(((x1 - x0) * f - 34, (y - y0) * f + 1), str(y),
                   fill=(255, 0, 0))

    # los laterales, en verde
    for y in range(y0, y1):
        li, ld = laterales(y)
        for x in (li, ld):
            px = int(round((x - x0) * f))
            if 0 <= px < (x1 - x0) * f:
                d.point((px, (y - y0) * f), fill=(0, 255, 0))

    d.text((3, 3), 'ROJO = fila que cruza de lateral a lateral   '
                   'VERDE = laterales medidos', fill=(255, 0, 0))
    salida = SALIDA / f'dentro_f{marco}_x{f}.png'
    grande.save(salida)
    print(f'  {salida}')

    print()
    print('=== filas que cruzan de lateral a lateral, agrupadas ===')
    grupos = []
    for y in range(y0, y1):
        li, ld = laterales(y)
        dentro = blanco[y, int(np.ceil(li)):int(np.floor(ld))]
        ok = dentro.size > 0 and dentro.all()
        if grupos and ok and y - grupos[-1][1] <= 2:
            grupos[-1][1] = y
        elif ok:
            grupos.append([y, y])
    for a, bb in grupos:
        print(f'  y={a}-{bb}  ({bb - a + 1} px de alto)  a {105 - (a + bb) / 2:+.1f} '
              f'px de la red (y=105)')


if __name__ == '__main__':
    main()
