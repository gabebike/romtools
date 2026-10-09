"""
buscar_frame.py - CUAL DE LOS 16 EMPAREJAMIENTOS (OAM x PANTALLA) COINCIDE.

sprites5.lua volco la OAM de los frames 30 a 45 y dos pantallas (del 30 y
del 45). Aqui se decodifica cada OAM y se compara con cada pantalla, con las
cuatro hipotesis de orden/disposicion, y se queda el mejor.

Si hay un 100 % (o cerca) el asunto esta resuelto: la decodificacion es
correcta y lo que fallaba era el momento en que se tomaba cada cosa.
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
from sweep_sprites import render  # noqa: E402

DATOS = Path(r'K:\Documents\Mesen2\LuaScriptData\Example')


def cargar_pantalla(nombre: str):
    im = Image.open(DATOS / nombre).convert('RGB')
    if im.size != (256, 224):
        im = im.resize((256, 224), Image.NEAREST)
    return np.asarray(im).astype(int)


def puntuar(a, m, pan):
    if not m.sum():
        return 0.0, 0, 0
    ig = int((np.abs(a[m] - pan[m]).sum(axis=1) == 0).sum())
    n = int(m.sum())
    return 100 * ig / n, ig, n


def main():
    oam0, cgram, vram = SR.leer_datos()
    pantallas = {}
    for n in (30, 45):
        f = DATOS / f'pantalla{n}.png'
        if f.exists():
            pantallas[n] = cargar_pantalla(f.name)

    print(f'{len(pantallas)} pantallas, '
          f'{len(list(DATOS.glob("oam_f*.bin")))} OAM\n')

    filas = []
    for f in sorted(DATOS.glob('oam_f*.bin')):
        nframe = int(f.stem.split('_f')[1])
        objs = SR.objetos(f.read_bytes())
        for npant, pan in pantallas.items():
            for orden in ('normal', 'invertido'):
                for disp in ('filas', 'columnas'):
                    a, m = render(objs, cgram, vram, orden, disp, 128)
                    pct, ig, total = puntuar(a, m, pan)
                    filas.append((pct, nframe, npant, orden, disp, ig, total))

    filas.sort(key=lambda x: -x[0])
    print(f'{"%":>7}{"oam":>6}{"pant":>6}  orden      disp     '
          f'{"iguales":>9}{"total":>7}')
    for pct, nf, npant, orden, disp, ig, total in filas[:20]:
        print(f'{pct:7.2f}{nf:6d}{npant:6d}  {orden:9s} {disp:8s} '
              f'{ig:9d}{total:7d}')
    if filas:
        mejor = filas[0]
        print(f'\nMEJOR: OAM frame {mejor[1]} vs pantalla {mejor[2]}, '
              f'orden={mejor[3]}, disp={mejor[4]} -> {mejor[0]:.2f} %')


if __name__ == '__main__':
    main()
