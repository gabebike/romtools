"""Lista la OAM entera, sin filtrar nada, para ver si se esta saltando
algun objeto. sprites_rom.objetos() filtra despues, aqui se muestra crudo."""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import sprites_rom as SR  # noqa: E402


def main():
    oam, cgram, vram = SR.leer_datos()
    objs = SR.objetos(oam)
    print('i     x     y  tile  attr pal pri grande hflip vflip  '
          'lo salta sprites_rom')
    for o in objs:
        vacio = (o['x'] == 0 and o['y'] == 0 and o['tile'] == 0
                 and o['attr'] == 0 and (o['yb'] >> 2) == 0)
        salta = not (o['tile'] or o['pal'] or (o['yb'] & 0xFC))
        marca = ''
        if salta and not vacio:
            marca = '  <== SALTADO'
        if vacio and not salta:
            marca = '  <== vacio pero no salta'
        if marca:
            print(f"{o['idx']:3d} {o['x']:5d} {o['y']:5d} {o['tile']:5d} "
                  f"{o['attr']:5d} {o['pal']:4d} {o['pri']:3d} {o['grande']:5d} "
                  f"{o['hflip']:5d} {o['vflip']:5d}{marca}")
    print()
    print('todos los que tienen algo de posicion o de tile:')
    for o in objs:
        if o['x'] or o['y'] or o['tile'] or o['attr']:
            print(f"{o['idx']:3d} x={o['x']:4d} y={o['y']:4d} "
                  f"tile={o['tile']:4d} attr={o['attr']:3d} pal={o['pal']} "
                  f"pri={o['pri']} grande={o['grande']} "
                  f"hf={o['hflip']} vf={o['vflip']}")


if __name__ == '__main__':
    main()
