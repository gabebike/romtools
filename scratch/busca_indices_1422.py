"""Busca todas las combinaciones (MODY, d2) de las tablas que reproducen
exactamente la P observada en cada impacto, para descubrir los indices reales.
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


def p_de(z):
    m = abs(z['1422'])
    p32 = z['32']
    for nombre, fn in (('N', lambda p: p), ('F3', lambda p: p + (p >> 3)),
                       ('F2', lambda p: p + (p >> 2)), ('B2', lambda p: p - (p >> 2))):
        for p in range(4 * p32, 4 * p32 + 4):
            if fn(p) == m:
                return nombre, p
    return '?', -1


print("combos (idxM,valM, idxD,valD) que dan la P exacta:")
for z in filas:
    rama, P = p_de(z)
    if P < 0:
        continue
    combos = []
    for im, mody in enumerate(B2A7):
        p35 = (z['spd'] * mody) >> 8
        # p35=0 -> P=0
        for id2, d2 in enumerate(B277):
            if (p35 * d2) >> 8 == P:
                combos.append((im, mody, id2, d2))
    # indices esperados
    idx_esp = (z['py'] - 0xF8) & 0xFF if (z['char'] & 1) == 0 else \
              ((0x100 if z['py'] >= 0xE0 else 0x108) - z['py']) & 0xFF
    dx = abs(z['tx'] - z['bx'])
    i277 = (dx & 0x1F0) >> 3
    ok_esp = any(im == idx_esp and id2 == i277 for im, _, id2, _ in combos)
    muestra = combos[:6]
    print(f"f={z['f']:6d} {rama} P={P:5d} py={z['py']:3d} ch={z['char']} "
          f"dx={dx:3d} esp=({idx_esp},{i277}) {'OK' if ok_esp else 'no'} "
          f"combos={len(combos)} {muestra}")
