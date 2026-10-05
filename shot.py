"""
shot.py - Reconstruir la tabla de golpes completa con sus 4 variantes.

Hallazgo: el relleno del formato de 2 bytes NO es fijo. En la tabla de golpes
era 0x40; en los mensajes del arbitro es 0x20. El renderer de texto solo mira
el byte par. Por eso la busqueda de anclas "BALL" fallaba: no existen como
bytes contiguos en ningun formato.

Ademas: cada nombre de golpe va seguido de sus variantes
   SENSYU + FORE-A SENSYU / FORE-B / BACK-A / BACK-B
El sufijo @@@@ es relleno, y el "A"/"B" final de SMASH/SERVICE es el boton.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom  # noqa: E402

r = SNESRom(r"M:\win\Smash Tennis (Europe).sfc")
d = r.data


def gl(o: int, n: int = 16) -> str:
    """Decodifica n glifos de 2 bytes. Solo el byte par lleva el caracter."""
    out = []
    for k in range(n):
        c = d[o + k * 2]
        out.append(' ' if c in (0x20, 0x40) else chr(c))
    return ''.join(out).rstrip()


def hd(o: int, n: int) -> str:
    out = []
    for i in range(0, n, 16):
        c = d[o + i:o + i + 16]
        hx = ' '.join(f'{b:02X}' for b in c)
        a = ''.join(chr(b) if 0x20 <= b < 0x7F else '.' for b in c)
        out.append(f'  ${r.offset_to_addr(o+i):06X}  {hx:<47}  |{a}|')
    return '\n'.join(out)


# Base de la tabla: bank 01 $018DB5, 24 entradas x 32 bytes
BASE = 0x8000 + (0x8DB5 - 0x8000)   # file 0x008DB5

print("=" * 84)
print("TABLA DE GOLPES COMPLETA  (bank 01, $018DB5, paso 32 bytes)")
print("=" * 84)
FAMILIA = ['SENSYU', 'KYOUTUU', 'VOLLEY(L)', 'L-VOLLEY', 'H-VOLLEY',
           'SMASH A', 'SMASH B', 'SERVICE A', 'SERVICE B']
VARIANTE = ['FORE-A', 'FORE-B', 'BACK-A', 'BACK-B', 'FORE-A', 'FORE-B',
            'BACK-A', 'BACK-B', 'FORE-A', 'FORE-B', 'BACK-A', 'BACK-B',
            'FORE-A', 'FORE-B', 'BACK-A', 'BACK-B',
            'A', 'B', 'A', 'B', None, None, None, None]

rows = []
for i in range(24):
    o = BASE + i * 32
    fam = gl(o, 8)
    var = gl(o + 16, 16)
    rows.append((i, fam, var))

print(f"  {'#':>2}  {'direccion':<10} {'familia':<10} {'variante':<12}")
for i, fam, var in rows:
    print(f"  {i:2d}  ${r.offset_to_addr(BASE + i*32):06X}   {fam:<10} {var:<12}")

print()
print("=" * 84)
print("AGRUPACION EN FAMILIAS")
print("=" * 84)
fam_actual = None
for i, fam, var in rows:
    if fam != fam_actual:
        print()
        print(f"  --- {fam} ---")
        fam_actual = fam
    print(f"      {var:<12} (entrada {i}, ${r.offset_to_addr(BASE+i*32):06X})")

print()
print("=" * 84)
print("VOLUMEN CRUDO de las 24 entradas")
print("=" * 84)
print(hd(BASE, 24 * 32))

print()
print("=" * 84)
print("LA TABLA EN EL BANCO 02 (la que se copia a WRAM $8E00)")
print("=" * 84)
B2 = 0x02 * 0x8000 + (0x8DB5 - 0x8000)
mismo = all(d[B2 + i * 32 + k] == d[BASE + i * 32 + k]
            for i in range(24) for k in range(32))
print(f"  banco 02 $028DB5: {'IDENTICA byte a byte' if mismo else 'DIFIERE'}")
for i in range(24):
    o = B2 + i * 32
    print(f"    {i:2d}  ${r.offset_to_addr(o):06X}  {gl(o,8):<10} {gl(o+16,16):<12}")