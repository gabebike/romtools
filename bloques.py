"""
bloques.py - Volcar en detalle TODAS las zonas de WRAM que cambian y que
todavia no estan identificadas.

Zonas conocidas y descartadas:
  $00200-$002C3  rampa de camara / scroll
  $0280+         tabla de seno
  $0104C-$0136D  datos de tilemap (capas de pantalla)
  $01420-$0143E  rampas de animacion
  $00000-$001FF  pagina directa y pila

Sin explicar:
  $00540-$005A6  cuatro bloques de 27 bytes -> 4 objetos?
  $00640-$0069B  otros cuatro
  $014C6-$014CB
  $01FE5-$01FE9
"""
from __future__ import annotations

import re
import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DIR = Path(r'K:\Documents\Mesen2\LuaScriptData\todo')
RE = re.compile(r'\b([0-9A-F]{5})=([0-9A-F]{2})')

BLOQUES = [(0x0540, 0x0560), (0x0580, 0x05A0),
           (0x0640, 0x0660), (0x0680, 0x06A0),
           (0x014C6, 0x014D0), (0x01FE5, 0x01FF0),
           (0x011AC, 0x011B8), (0x011D0, 0x011D8),
           (0x005A0, 0x005B0), (0x005E8, 0x005F0)]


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


def main():
    base, orden, cambios = cargar()
    n = len(orden)

    campos = set()
    for ini, fin in BLOQUES:
        for a in range(ini, fin):
            campos.add(a)
    campos = sorted(campos)

    est = bytearray(base)
    b8 = {a: [] for a in campos}
    for fr in orden:
        for a, v in cambios[fr].items():
            est[a] = v
        for a in campos:
            b8[a].append(est[a])

    print(f'muestras: {n} (frames {orden[0]}..{orden[-1]})')
    print()

    for ini, fin in BLOQUES:
        print('=' * 70)
        print(f'BLOQUE ${ini:04X}-${fin:04X}   (como bytes)')
        print('=' * 70)
        print('  addr  min..max   cambia   primeros valores')
        for a in range(ini, fin):
            s = b8[a]
            c = sum(1 for i in range(n - 1) if s[i + 1] != s[i])
            if c == 0 and min(s) == max(s):
                continue
            mu = ' '.join(f'{s[i]:3d}' for i in range(0, min(n, 18)))
            print(f'  ${a:04X} {min(s):3d}..{max(s):<3d} {c:5d}   {mu}')
        print()

    print('=' * 70)
    print('LOS MISMOS BLOQUES como palabras de 16 bits')
    print('=' * 70)
    for ini, fin in BLOQUES:
        print(f'--- ${ini:04X} ---')
        for a in range(ini, fin - 1, 2):
            v = [b8[a][i] | (b8[a + 1][i] << 8) for i in range(n)]
            c = sum(1 for i in range(n - 1) if v[i + 1] != v[i])
            if c == 0 and min(v) == max(v):
                continue
            mu = ' '.join(f'{v[i]:5d}' for i in range(0, min(n, 16)))
            print(f'  ${a:04X} {min(v):6d}..{max(v):<6d} c={c:4d}  {mu}')
        print()


if __name__ == '__main__':
    main()
