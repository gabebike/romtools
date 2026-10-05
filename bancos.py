"""
bancos.py - Histograma por banco de WRAM: que direcciones cambian y cuantas.

Responde a la pregunta que faltaba: mis analisis anteriores asumian que el
estado vivia en el banco 0. Este volcado de los 128 KB dice si es cierto.
"""
from __future__ import annotations

import re
import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DIR = Path(r'K:\Documents\Mesen2\LuaScriptData\todo')
RE = re.compile(r'\b([0-9A-F]{5})=([0-9A-F]{2})')


def main():
    por_banco = defaultdict(set)
    cambios = defaultdict(int)
    muestras = 0
    total = 0
    for ln in (DIR / 'cambios.txt').read_text(errors='replace').splitlines():
        if not ln.startswith('F'):
            continue
        muestras += 1
        for m in RE.finditer(ln):
            a = int(m.group(1), 16)
            b = a // 0x8000
            por_banco[b].add(a)
            cambios[b] += 1
            total += 1

    print(f'muestras      : {muestras}')
    print(f'cambios       : {total:,}'.replace(',', '.'))
    print(f'bancos con actividad: {len(por_banco)} de 32')
    print()
    print(f"{'banco':>5} {'dirs':>6} {'cambios':>9} {'por frame':>10}  rango")
    for b in sorted(por_banco):
        ds = sorted(por_banco[b])
        pf = cambios[b] / max(1, muestras)
        print(f'{b:5d} {len(ds):6d} {cambios[b]:9d} {pf:10.1f}  '
              f'${ds[0]:05X}..${ds[-1]:05X}')

    print()
    print(f'total de direcciones distintas que cambian: '
          f'{sum(len(v) for v in por_banco.values()):,}'.replace(',', '.'))

    # Bloques contiguos de 16 bytes con actividad, en cada banco
    print()
    print('=== bloques de 16 B con actividad (banco, offset, nº bytes) ===')
    for b in sorted(por_banco):
        ds = sorted(por_banco[b])
        grupo = []
        for a in ds:
            if grupo and a == grupo[-1] + 1:
                grupo.append(a)
            else:
                if len(grupo) >= 4:
                    print(f'  banco {b:02d}  ${grupo[0]:05X}-${grupo[-1]+1:05X}  '
                          f'{len(grupo)} bytes')
                grupo = [a]
        if len(grupo) >= 4:
            print(f'  banco {b:02d}  ${grupo[0]:05X}-${grupo[-1]+1:05X}  '
                  f'{len(grupo)} bytes')


if __name__ == '__main__':
    main()
