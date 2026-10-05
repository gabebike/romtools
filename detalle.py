"""
detalle.py - Volcar trayectorias detalladas de los campos，这才 interestinges.

Campos que merecen ojo:
  $100E/$110E/$120E/$130E  0..65535 con distinta frecuencia de cambio por
                           registro -> 4 objetos. Rango de 16 bits = angulo.
  $104C-$1054 y $1064-$106C los dos bloques de 5 palabras de cada registro
  $0280+                   tabla de seno (0..~30 con forma de coseno)
"""
from __future__ import annotations

import re
import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DIR = Path(r'K:\Documents\Mesen2\LuaScriptData\todo')
RE = re.compile(r'\b([0-9A-F]{5})=([0-9A-F]{2})')

CAMPOS = []
for b in (0x1000, 0x1100, 0x1200, 0x1300):
    CAMPOS.append(b + 0x0E)
    for k in range(6):
        CAMPOS.append(b + 0x4C + k * 2)
        CAMPOS.append(b + 0x64 + k * 2)
    CAMPOS.append(b + 0x06)
CAMPOS += [0x0280 + k * 2 for k in range(10)]


def cargar():
    base = bytearray()
    for ln in (DIR / 'base.hex').read_text(errors='replace').splitlines():
        ln = ln.strip()
        if ln:
            base.extend(bytes.fromhex(ln))
    orden = []
    cambios = defaultdict(dict)
    for ln in (DIR / 'cambios.txt').read_text(errors='replace').splitlines():
        if not ln.startswith('F'):
            continue
        cab, _, resto = ln.partition(' ')
        fr = int(cab[1:])
        orden.append(fr)
        for m in RE.finditer(resto):
            cambios[fr][int(m.group(1), 16)] = int(m.group(2), 16)
    return base, orden, cambios


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def main():
    base, orden, cambios = cargar()
    n = len(orden)
    est = bytearray(base)
    series = {a: [] for a in CAMPOS}
    for fr in orden:
        for a, v in cambios[fr].items():
            est[a] = v
        for a in CAMPOS:
            series[a].append(est[a] | (est[a + 1] << 8))

    print(f'muestras: {n} (frames {orden[0]}..{orden[-1]})\n')

    def volcar(a, etiqueta, nshow=44):
        s = series.get(a)
        if not s:
            return
        print(f'--- {etiqueta}  ${a:04X} ---')
        print(f'    rango {min(s)}..{max(s)}   como signed {s16(min(s))}..{s16(max(s))}')
        for i in range(0, min(n, nshow), 2):
            fila = ' '.join(f'{s[j]:6d}' for j in range(i, min(i + 2, n), 1))
            print(f'    f{orden[i]:5d}  {fila}')

    for b in (0x1000, 0x1100, 0x1200, 0x1300):
        print('=' * 66)
        print(f'REGISTRO ${b:04X}')
        print('=' * 66)
        volcar(b + 0x0E, 'campo +0E (0..65535)')
        for k in range(6):
            volcar(b + 0x4C + k * 2, f'campo +{0x4C + k * 2:02X}')
        print()
        volcar(b + 0x06, 'campo +06')
        print()

    print('=' * 66)
    print('TABLA DE SENO $0280+')
    print('=' * 66)
    for k in range(10):
        volcar(0x0280 + k * 2, f'seno[{k}]', nshow=24)


if __name__ == '__main__':
    main()
