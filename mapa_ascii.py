"""
mapa_ascii.py - MAPA DE TEXTO DE UNA ZONA, PANTALLA CONTRA DECODIFICADO.

Con las imagenes no se ve donde esta el fallo: un pixel de mas y todo
queda desalineado a ojo. Aqui se imprime texto, marcando pixel a pixel:

    =   los dos dicen lo mismo
    X   yo pinto algo y la SNES pinta OTRO color
    +   la SNES pinta y yo no pinto nada (me falta)
    .   los dos dejan el fondo

Se usa solo para mirar. Cambia la ZONA a pie de fichero.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import sprites_rom as SR   # noqa: E402
from sweep_sprites import render   # noqa: E402

DATOS = Path(r'K:\Documents\Mesen2\LuaScriptData\Example')

# la zona y el orden a mirar
ZONA = (44, 10, 72, 50)        # el jugador lejano
ORDEN = 'invertido'
DISP = 'filas'


def main() -> None:
    oam, cgram, vram = SR.leer_datos()
    ruta = DATOS / 'oam_f30.bin'
    if ruta.exists():
        oam = ruta.read_bytes()
    objs = SR.objetos(oam)
    a, m = render(objs, cgram, vram, ORDEN, DISP, 128)

    pan = Image.open(DATOS / 'pantalla30.png').convert('RGB')
    if pan.size != (256, 224):
        pan = pan.resize((256, 224), Image.NEAREST)
    pan = np.asarray(pan).astype(int)

    x0, y0, x1, y1 = ZONA
    print(f'ZONA {ZONA}  orden={ORDEN} disp={DISP}')
    print(f'{"":6s}' + ''.join(str((x // 10) % 10) for x in range(x0, x1)))
    print(f'{"":6s}' + ''.join(str(x % 10) for x in range(x0, x1)))
    for y in range(y0, y1):
        linea = []
        for x in range(x0, x1):
            d = int(np.abs(a[y, x] - pan[y, x]).sum())
            if m[y, x] and d == 0:
                c = '='
            elif m[y, x]:
                c = 'X'
            elif d > 0:
                c = '+'
            else:
                c = '.'
            linea.append(c)
        print(f'{y:5d}  ' + ''.join(linea))

    print('\nleyenda: = igual  X yo pinto distinto  + la SNES pinta y yo no  '
          '. fondo igual')


if __name__ == '__main__':
    main()
