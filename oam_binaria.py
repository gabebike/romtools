"""
oam_binaria.py - LOS BYTES CRUDOS DE LA OAM EN BINARIO.

Para decidir el significado de los 8 bits del byte de atributos sin suponer
nada: se imprime el byte tal cual, con su numero de objeto, y al lado que dice
la pantalla en esa zona (el color real), para poder cruzar los dos.

La duda es concreta: con "paleta = bits 1-3" (lo que se ha usado hasta aqui)
el jugador de cerca sale con la paleta 4 y la pantalla pinta marrones, que
son de la paleta 0 o la 2. O sea que o el campo de paleta es otro, o hay algo
mas.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import sprites_rom as SR   # noqa: E402

DATOS = Path(r'K:\Documents\Mesen2\LuaScriptData\Example')
OBJETOS = [8, 9, 16, 17, 18, 19, 20, 21, 22, 80, 81, 82, 83, 84, 56, 57, 58]


def bits(v: int) -> str:
    return format(v, '08b')


def main() -> None:
    ruta = DATOS / 'oam_f30.bin'
    oam = ruta.read_bytes() if ruta.exists() else SR.leer_datos()[0]
    objs = SR.objetos(oam)
    print('idx    x     y  tilebyte attrbyte   attr en binario    '
          'pal(1-3) pri(4-5) h v  tileMSB')
    for i in OBJETOS:
        o = objs[i]
        tb = oam[i * 4 + 2]
        ab = oam[i * 4 + 3]
        print(f'{i:3d} {o["x"]:5d} {o["y"]:5d}  {tb:8d} {ab:8d}   '
              f'{bits(ab)}  {(ab >> 1) & 7:7d} {(ab >> 4) & 3:7d} '
              f'{(ab >> 6) & 1} {(ab >> 7) & 1}  {ab & 1}')
    print()
    print('probando los distintos campos de paleta posibles:')
    for i in OBJETOS:
        ab = oam[i * 4 + 3]
        p13 = (ab >> 1) & 7
        p02 = ab & 7
        p24 = (ab >> 2) & 7
        p35 = (ab >> 3) & 7
        p46 = (ab >> 4) & 7
        print(f'  obj{i:3d}  bits1-3={p13}  bits0-2={p02}  bits2-4={p24}  '
              f'bits3-5={p35}  bits4-6={p46}')


if __name__ == '__main__':
    main()
