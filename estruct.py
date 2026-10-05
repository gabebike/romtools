"""
estruct.py - Desglosar los registros de $100 bytes del banco 0.

Hallazgo previo: de los 131072 bytes de WRAM solo 802 cambian, todos en el
banco 0 (210 cambios por frame). Forman estructuras regulares:
    $0104C-$01055 (9 B) y $01064-$0106D (9 B)
    $0114C-$01155        $01164-$0116D
    $0124C-$01255        $01264-$0126D
    $0134C-$01355        $01364-$0136D
O sea 4 registros de $100 bytes (bases $1000/$1100/$1200/$1300), cada uno con
dos campos de 9 bytes.

Reconstruye la serie completa y la imprime como palabras de 16 bits.
"""
from __future__ import annotations

import re
import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DIR = Path(r'K:\Documents\Mesen2\LuaScriptData\todo')
RE = re.compile(r'\b([0-9A-F]{5})=([0-9A-F]{2})')

BASES = [0x1000, 0x1100, 0x1200, 0x1300]
ZONAS = [('camara', 0x0200, 0x02C4),
         ('medio', 0x0540, 0x05A0),
         ('medio2', 0x0640, 0x069C),
         ('anim', 0x1420, 0x1440),
         ('cima', 0x01FE0, 0x01FF0)]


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
    print(f'muestras: {n} (frames {orden[0]}..{orden[-1]})')
    acted = set()
    for fr in orden:
        acted.update(cambios[fr].keys())
    print(f'direcciones activas: {len(acted)}')

    campos = set()
    for b in BASES:
        for off in (0x000, 0x006, 0x04C, 0x064):
            for k in range(5):
                campos.add(b + off + k * 2)
    for _nm, ini, fin in ZONAS:
        for a in range(ini, fin, 2):
            campos.add(a)
    campos = sorted(a for a in campos if a + 1 < len(base))

    est = bytearray(base)
    series = {a: [] for a in campos}
    for fr in orden:
        for a, v in cambios[fr].items():
            est[a] = v
        for a in campos:
            series[a].append(est[a] | (est[a + 1] << 8))

    print()
    print('=== registros de $100: campos como 16 bits (min..max(cambios)) ===')
    for b in BASES:
        print(f'  --- base ${b:04X} ---')
        for off in (0x000, 0x006, 0x04C, 0x064):
            partes = []
            for k in range(5):
                a = b + off + k * 2
                s = series.get(a)
                if not s:
                    continue
                c = sum(1 for i in range(len(s) - 1) if s[i + 1] != s[i])
                partes.append(f'+{off + k * 2:02X}:{min(s)}..{max(s)}({c})')
            if partes:
                print('      ' + '  '.join(partes))

    print()
    print('=== zonas sueltas: 16 bits que cambian ===')
    for nm, ini, fin in ZONAS:
        print(f'  --- {nm}: ${ini:04X}-${fin:04X} ---')
        for a in range(ini, fin, 2):
            s = series.get(a)
            if not s:
                continue
            c = sum(1 for i in range(len(s) - 1) if s[i + 1] != s[i])
            if c == 0:
                continue
            muestra = ' '.join(str(s[i]) for i in range(0, min(n, 24), 2))
            print(f'    ${a:04X} {min(s):6d}..{max(s):6d} c={c:4d}  {muestra}')


if __name__ == '__main__':
    main()
