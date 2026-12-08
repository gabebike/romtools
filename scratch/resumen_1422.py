"""Resumen de los 98 impactos: rama, factor M/P y distribucion de ids."""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

ROM = Path(r"R:\win\Smash Tennis (Europe).sfc")
LOG = Path(r"R:\Documents\Mesen2\LuaScriptData\sonda_tabla_golpes\golpes.log")
d = ROM.read_bytes()
B2A7 = list(d[0x00B2A7:0x00B350])
B277 = [d[0x00B277 + 2 * i] | (d[0x00B277 + 2 * i + 1] << 8) for i in range(24)]

ent = None
filas = []
for linea in LOG.read_text(encoding='utf-8', errors='replace').splitlines():
    if linea.startswith('ENT '):
        ent = {}
        for par in linea.split()[1:]:
            k, _, v = par.partition('=')
            ent[k] = int(v, 16) if k in ('A', 'Y', 'char') else int(v)
    elif linea.startswith('PROF ') and ent is not None:
        for par in linea.split()[1:]:
            k, _, v = par.partition('=')
            ent[k] = int(v, 16) if k in ('A', '30', '32') else int(v)
        ent['d2vx'] = None
        filas.append(ent)
    elif linea.startswith('VX ') and filas and filas[-1].get('d2vx') is None:
        for par in linea.split()[1:]:
            k, _, v = par.partition('=')
            if k == 'd2':
                filas[-1]['d2vx'] = int(v)

cuenta = Counter()
ids = Counter()
for z in filas:
    if z.get('d2vx') is None:
        continue
    idx = (z['py'] - 0xF8) & 0xFF if (z['char'] & 1) == 0 else \
          ((0x100 if z['py'] >= 0xE0 else 0x108) - z['py']) & 0xFF
    p35 = (z['spd'] * B2A7[idx]) >> 8
    P = (p35 * z['d2vx']) >> 8
    m = abs(z['1422'])
    ramas = {n: fn(P) for n, fn in
             (('N', lambda p: p), ('F3', lambda p: p + (p >> 3)),
              ('F2', lambda p: p + (p >> 2)), ('B2', lambda p: p - (p >> 2)))}
    nombres = [n for n, v in ramas.items() if v == m]
    clave = '/'.join(nombres) if nombres else '?'
    factor = (m / P) if P else 0.0
    cuenta[(clave, round(factor, 3))] += 1
    ids[z['id']] += 1

print("ramas (nombre, factor) x veces:")
for k, v in sorted(cuenta.items(), key=lambda kv: (kv[0][0], kv[0][1])):
    print(f"  {k[0]:>4}  x{v:4d}  factor~{k[1]:.3f}   ids={k[1]}")

print()
print("ids de golpe (rom $10B8) presentes:")
for i in sorted(ids):
    print(f"  id={i:2d} (0x{i:02X}) x{ids[i]}")

print()
print("ids en [0x10,0x28):", sorted(i for i in ids if 0x10 <= i < 0x28))
