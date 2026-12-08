"""Valida la modulacion de $1422 con los 98 impactos de sonda_tabla_golpes.

La sonda guarda en PROF:
  1422 = resultado final (con signo)
  32   = p >> 2, donde p = (p35 * d2) >> 8 es la velocidad base
  30   = |1422| (magnitud)

Se comprueba, para p en [4*32, 4*32+3], cual de las cuatro formulas
    p, p - (p>>2), p + (p>>2), p + (p>>3)
coincide con |1422|.  Es la parte de direccion adelante/atras.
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

formulas = {
    'p': lambda p: p,
    'p-p>>2': lambda p: p - (p >> 2),
    'p+p>>2': lambda p: p + (p >> 2),
    'p+p>>3': lambda p: p + (p >> 3),
    'p-p>>3': lambda p: p - (p >> 3),
}

cuenta = Counter()
detalle = []
for z in filas:
    p32 = z['32']
    mag = abs(z['1422'])
    ops = []
    for p in range(4 * p32, 4 * p32 + 4):
        for nombre, fn in formulas.items():
            if fn(p) == mag:
                ops.append((nombre, p))
    nombres = sorted(set(n for n, _ in ops))
    if len(nombres) == 1:
        cuenta[nombres[0]] += 1
    else:
        cuenta['AMBIGUO:' + ','.join(nombres)] += 1
        detalle.append((z['f'], z['32'], z['1422'], p32, nombres))

print(f"impactos: {len(filas)}")
for k, v in cuenta.most_common():
    print(f"  {k:24s} {v:3d}")

print()
print("ambiguos:")
for f, p32, r, _, nombres in detalle[:20]:
    print(f"  f={f} p32={p32} 1422={r} -> {nombres}")

# Cuantos caen en cada formula si se elige p=4*p32 (sin ambiguedad)
print()
print("Con p = 4*p32 exacto:")
c2 = Counter()
for z in filas:
    p = 4 * z['32']
    mag = abs(z['1422'])
    for nombre, fn in formulas.items():
        if fn(p) == mag:
            c2[nombre] += 1
print(dict(c2))
