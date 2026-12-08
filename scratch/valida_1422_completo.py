"""Valida la formula COMPLETA de $1422 con los 98 impactos (corregida).

Correcciones frente a la version anterior:
  * d2 NO es $B277[(dx & 0x1F0) >> 3]; el codigo hace LDA $B277,X con
    X = (dx & 0x1F0) >> 3, y X es OFFSET DE BYTE de una tabla de palabras.
    El indice real de palabra es (dx & 0x1F0) >> 4.
  * d2 se toma de la linea VX (la que se lee tras $B3B1), no de ENT: la de
    ENT es el valor anterior, aun no reescrito por este golpe.

Modelo estatico ($81:B35F..$B438):
    X    = $10B8,Y
    MODY = $B2A7[idx]
    p35  = (Spd * MODY) >> 8
    d2   = $B277[(|$10D0-$142B| & 0x1F0) >> 4]
    P    = (p35 * d2) >> 8
    $32 = P>>2, $30 = P>>3 antes de la rama; $30 = M tras la rama.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

ROM = Path(r"R:\win\Smash Tennis (Europe).sfc")
LOG = Path(r"R:\Documents\Mesen2\LuaScriptData\sonda_tabla_golpes\golpes.log")
d = ROM.read_bytes()
B2A7 = list(d[0x00B2A7:0x00B350])
B277 = [d[0x00B277 + 2 * i] | (d[0x00B277 + 2 * i + 1] << 8) for i in range(32)]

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
                filas[-1]['f_vx'] = int(filas[-1].get('f_vx', 0))

print(f"{'f':>6} {'id':>3} {'ch':>2} {'py':>3} {'idx':>3} {'MODY':>4} {'spd':>3} "
      f"{'p35':>3} {'dx':>3} {'i2':>2} {'d2':>4} {'P':>4} {'32':>4} {'M':>4} "
      f"{'rama':>4} {'Mpred':>5} {'ok':>3}")
ok_p = ok_p32 = ok_m = ok_rama = 0
n = 0
for z in filas:
    if z.get('d2vx') is None:
        print(f"{z['f']:6d} sin linea VX")
        continue
    n += 1
    idx = (z['py'] - 0xF8) & 0xFF if (z['char'] & 1) == 0 else \
          ((0x100 if z['py'] >= 0xE0 else 0x108) - z['py']) & 0xFF
    dx = abs(z['tx'] - z['bx'])
    i2 = (dx & 0x1F0) >> 4
    d2 = z['d2vx']
    if idx >= len(B2A7) or i2 >= len(B277):
        print(f"{z['f']:6d} FUERA idx={idx} i2={i2}")
        continue
    mody = B2A7[idx]
    p35 = (z['spd'] * mody) >> 8
    pred = (p35 * d2) >> 8
    m = abs(z['1422'])
    p32 = z['32']
    ramas = {nombre: fn(pred) for nombre, fn in
             (('N', lambda p: p), ('F3', lambda p: p + (p >> 3)),
              ('F2', lambda p: p + (p >> 2)), ('B2', lambda p: p - (p >> 2)))}
    nombres = [k for k, v in ramas.items() if v == m]
    rama = '/'.join(nombres) if nombres else '-'
    okp = (p32 == pred >> 2)
    ok_p += okp
    ok_p32 += okp
    ok_m += (z['30'] == m)
    ok_rama += bool(nombres)
    if not okp or not nombres:
        print(f"{z['f']:6d} {z['id']:3d} {z['char']:2d} {z['py']:3d} {idx:3d} {mody:4d} "
              f"{z['spd']:3d} {p35:3d} {dx:3d} {i2:2d} {d2:4d} {pred:4d} {p32:4d} "
              f"{m:4d} {rama:>5} {ramas:>20} {'NO':>3}")
print()
print(f"impactos con VX: {n}")
print(f"$32 == P>>2 (P exacto a 2 bits): {ok_p}/{n}")
print(f"$30 == |$1422|:                  {ok_m}/{n}")
print(f"|$1422| == alguna de las 4 ramas: {ok_rama}/{n}")
