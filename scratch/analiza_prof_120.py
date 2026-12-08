"""Analiza los 98 impactos de sonda_tabla_golpes para reconstruir $1422.

p = $35 tras el segundo producto; la sonda guarda $32 = p>>2.
d2 real = B277[(|tx-bx| & 0x1F0)>>3], no el d2 de ENTRY (que es previo).
Se despeja MODY de p, d2 y Spd y se compara con $102F / $106E.
"""
from __future__ import annotations

import statistics
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

LOG = Path(r"R:\Documents\Mesen2\LuaScriptData\sonda_tabla_golpes\golpes.log")
ROM = Path(r"R:\win\Smash Tennis (Europe).sfc")

d = ROM.read_bytes()
B2A7 = list(d[0x00B2A7:0x00B350])
B277 = []
for i in range(24):
    B277.append(d[0x00B277 + 2 * i] | (d[0x00B277 + 2 * i + 1] << 8))


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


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

print(f"impactos: {len(filas)}")
print(f"{'f':>6} {'spd':>3} {'py':>3} {'side':>4} {'id':>3} {'tx':>3} {'bx':>3}"
      f" {'dx':>4} {'i277':>4} {'d2':>5} {'1422':>6} {'p32':>4} {'p':>4}"
      f" {'p35':>4} {'MODY':>5} {'idxA':>5} {'idxB':>5}")
for z in filas:
    p32 = z['32']
    p = 4 * p32
    dx = abs(z['tx'] - z['bx'])
    i277 = (dx & 0x1F0) >> 3
    d2 = B277[i277] if i277 < len(B277) else -1
    p35 = (p * 256) // d2 if d2 > 0 else -1
    mody = (p35 * 256) // z['spd'] if p35 > 0 and z['spd'] else -1
    idxA = (z['py'] - 0xF8) & 0xFF
    idxB = ((0x100 if z['py'] >= 0xE0 else 0x108) - z['py']) & 0xFF
    print(f"{z['f']:6d} {z['spd']:3d} {z['py']:3d} {z['char']:4d} {z['id']:3d}"
          f" {z['tx']:3d} {z['bx']:3d} {dx:4d} {i277:4d} {d2:5d}"
          f" {z['1422']:6d} {p32:4d} {p:4d} {p35:4d} {mody:5d} {idxA:5d} {idxB:5d}")

print()
print("MODY implicito por (side, idx candidato), con d2 de B277:")
for etiqueta, fn in (
    ("A py-0xF8", lambda z: (z['py'] - 0xF8) & 0xFF),
    ("B 0x100/108-py", lambda z: ((0x100 if z['py'] >= 0xE0 else 0x108) - z['py']) & 0xFF),
):
    pares = []
    for z in filas:
        p32 = z['32']
        p = 4 * p32
        dx = abs(z['tx'] - z['bx'])
        i277 = (dx & 0x1F0) >> 3
        if i277 >= len(B277):
            continue
        d2 = B277[i277]
        p35 = (p * 256) // d2 if d2 else 0
        mody = (p35 * 256) // z['spd'] if z['spd'] else 0
        idx = fn(z)
        if idx < len(B2A7):
            pares.append((z['char'], idx, B2A7[idx], mody))
    print(f"  {etiqueta}: {len(pares)} dentro; "
          f"aciertos exactos={sum(1 for _, _, t, m in pares if t == m)}")
    for side in (0, 1, 2, 3):
        v = [(idx, t, m) for s, idx, t, m in pares if s == side]
        if v:
            print(f"    side={side}: n={len(v)} tabla={statistics.median(x[1] for x in v):.0f} "
                  f"implicito={statistics.median(x[2] for x in v):.0f} "
                  f"idx med={statistics.median(x[0] for x in v):.0f}")

print()
print("p32 vs p/4 exacto (p = 4*p32..+3):")
for z in filas[:12]:
    print(z['f'], z['32'], z['1422'])
