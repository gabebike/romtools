"""Clasifica cada uno de los 98 impactos en la rama exacta de $1422.

P = ($35/$36) tras el segundo producto; $32 = P>>2 (lo guarda la sonda).
M = |$1422| = resultado final.  Se busca, para P en [4*$32, 4*$32+3],
que formula da M:
    N   M = P
    F3  M = P + (P>>3)
    F2  M = P + (P>>2)
    B2  M = P - (P>>2)
y se cruza con $10B8 (b1), $14B8 (id), personaje y altura de pelota.
"""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
LOG = Path(r"R:\Documents\Mesen2\LuaScriptData\sonda_tabla_golpes\golpes.log")

filas = []
ent = None
for linea in LOG.read_text(encoding='utf-8', errors='replace').splitlines():
    if linea.startswith('ENT '):
        z = {}
        for par in linea.split()[1:]:
            k, _, v = par.partition('=')
            z[k] = int(v, 16) if k in ('A', 'Y', 'char') else int(v)
        ent = z
    elif linea.startswith('PROF ') and ent is not None:
        z = {}
        for par in linea.split()[1:]:
            k, _, v = par.partition('=')
            z[k] = int(v, 16) if k in ('A', '30', '32') else int(v)
        ent.update(z)
        filas.append(ent)
        ent = None

formulas = [
    ('N', lambda p: p),
    ('F3', lambda p: p + (p >> 3)),
    ('F2', lambda p: p + (p >> 2)),
    ('B2', lambda p: p - (p >> 2)),
]

print(f"{'f':>6} {'b1':>4} {'id':>3} {'ch':>2} {'py':>4} {'bz':>3} {'spd':>3} "
      f"{'32':>4} {'M':>5} {'rama':>6} {'P':>5}")
cuenta = Counter()
por_b1 = {}
for z in filas:
    p2 = z['32']
    m = abs(z['1422'])
    ops = []
    for p in range(4 * p2, 4 * p2 + 4):
        for nombre, fn in formulas:
            if fn(p) == m:
                ops.append((nombre, p))
    nombres = sorted(set(n for n, _ in ops))
    pistas = [p for n, p in ops]
    if len(nombres) == 1:
        rama = nombres[0]
        p = pistas[0]
    else:
        rama = '?' + ','.join(nombres)
        p = pistas[0] if pistas else -1
    cuenta[rama] += 1
    por_b1.setdefault((z['b1'], rama), 0)
    por_b1[(z['b1'], rama)] += 1
    print(f"{z['f']:6d} {z['b1']:4d} {z['id']:3d} {z['char']:2d} {z['py']:4d} {z['bz']:3d} "
          f"{z['spd']:3d} {p2:4d} {m:5d} {rama:>6} {p:5d}")

print()
print("recuento por rama:")
for k, v in cuenta.most_common():
    print(f"  {k:8s} {v:3d}")

print()
print("b1 -> ramas (solo b1 con 2+ impactos):")
b1s = Counter(z['b1'] for z in filas)
for b1, n in sorted(b1s.items()):
    if n >= 2:
        ramas = Counter(r for (bb, r) in por_b1 if bb == b1 for _ in range(por_b1[(bb, r)]))
        print(f"  b1={b1:3d} (n={n:2d}): {dict(ramas)}")
