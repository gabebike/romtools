"""Para cada impacto, despeja que MODY de $B2A7 hace falta para reproducir
exactamente P (y por tanto $1422), y busca el indice de tabla que lo cumple.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

ROM = Path(r"R:\win\Smash Tennis (Europe).sfc")
LOG = Path(r"R:\Documents\Mesen2\LuaScriptData\sonda_tabla_golpes\golpes.log")
d = ROM.read_bytes()
B2A7 = list(d[0x00B2A7:0x00B350])
B277 = [d[0x00B277 + 2 * i] | (d[0x00B277 + 2 * i + 1] << 8) for i in range(24)]

filas = []
ent = None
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
        filas.append(ent)
        ent = None


def rama_y_p(z):
    m = abs(z['1422'])
    p32 = z['32']
    for nombre, fn in (('N', lambda p: p), ('F3', lambda p: p + (p >> 3)),
                       ('F2', lambda p: p + (p >> 2)), ('B2', lambda p: p - (p >> 2))):
        for p in range(4 * p32, 4 * p32 + 4):
            if fn(p) == m:
                return nombre, p
    return '?', -1


print(f"{'f':>6} {'id':>4} {'ch':>2} {'py':>4} {'bz':>3} {'spd':>3} {'d2':>5} "
      f"{'M':>5} {'rama':>4} {'P':>5} {'p35':>4} {'MODY':>4} {'idx':>4}")
fallos = 0
for z in filas:
    dx = abs(z['tx'] - z['bx'])
    i277 = (dx & 0x1F0) >> 3
    d2 = B277[i277] if i277 < len(B277) else -1
    rama, p = rama_y_p(z)
    # p35 que reproduce p con ese d2
    cand = [k for k in range(256) if (k * d2) >> 8 == p] if d2 > 0 else []
    if not cand:
        print(f"{z['f']:6d} id={z['id']:2d} ch={z['char']} py={z['py']} SIN p35 para P={p} d2={d2}")
        fallos += 1
        continue
    p35 = cand[0]
    mods = [k for k in range(256) if (z['spd'] * k) >> 8 == p35]
    if not mods:
        print(f"{z['f']:6d} SIN MODY para p35={p35} spd={z['spd']}")
        fallos += 1
        continue
    lo, hi = mods[0], mods[-1]
    idxs = [i for i, v in enumerate(B2A7) if lo <= v <= hi]
    idx_txt = ','.join(str(i) for i in idxs[:4]) + ('...' if len(idxs) > 4 else '')
    print(f"{z['f']:6d} {z['id']:4d} {z['char']:2d} {z['py']:4d} {z['bz']:3d} {z['spd']:3d} {d2:5d} "
          f"{abs(z['1422']):5d} {rama:>4} {p:5d} {p35:4d} {lo:4d}-{hi:<3d} {idx_txt}")
print(f"\nfallos: {fallos}")
