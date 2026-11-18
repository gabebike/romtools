"""
refs.py - Cross-referencias a la tabla de golpes, para llegar al dispatcher.

La tabla esta en bank 01 $018DB5 y hay una copia en bank 02 $028DB5 que se
carga a WRAM $8E00. Los punteros de 16 bits a bank 01/$018xxx son $8Dxx..$90xx.
Buscamos todas las apariciones de esos valores en el ROM.
"""
from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom  # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

LO, HI = 0x8DB5, 0x90B5     # rango 16-bit de la tabla en bank 01

print("=" * 84)
print("1) TODAS las apariciones de punteros $8Dxx-$90xx en el ROM")
print("=" * 84)
hits = []
for i in range(0, len(d) - 1):
    v = d[i] | (d[i + 1] << 8)
    if LO <= v <= HI:
        hits.append((i, v))

print(f"  total: {len(hits)}")
bancos = defaultdict(int)
for off, v in hits:
    bancos[off // 0x8000] += 1
print(f"  reparto por banco: {dict(sorted(bancos.items()))}")

print()
print("=" * 84)
print("2) PUNTEROS EN PESO (los que realmente usa el juego)")
print("=" * 84)
from collections import Counter
c = Counter(v for _, v in hits)
for v, n in c.most_common(40):
    o = v - 0x8000        # offset de fichero en bank 01
    fam = ''
    k = (v - LO) // 32
    if 0 <= k < 24:
        fam = ['SENSYU FORE-A', 'SENSYU FORE-B', 'SENSYU BACK-A', 'SENSYU BACK-B',
               'KYOUTUU FORE-A', 'KYOUTUU FORE-B', 'KYOUTUU BACK-A', 'KYOUTUU BACK-B',
               'VOLLEY(L) FORE-A', 'VOLLEY(L) FORE-B', 'VOLLEY(L) BACK-A',
               'VOLLEY(L) BACK-B', 'L-VOLLEY FORE-A', 'L-VOLLEY FORE-B',
               'L-VOLLEY BACK-A', 'L-VOLLEY BACK-B', 'H-VOLLEY FORE-A',
               'H-VOLLEY FORE-B', 'H-VOLLEY BACK-A', 'H-VOLLEY BACK-B',
               'SMASH A', 'SMASH B', 'SERVICE A', 'SERVICE B'][k]
    print(f"  ${v:04X}  x{n:<4} {fam}")

print()
print("=" * 84)
print("3) RUTINAS EN BANK 01/02/03 QUE LEEN ESOS PUNTEROS")
print("=" * 84)
vals = set(c)
for bnk in (0x01, 0x02, 0x03, 0x06, 0x07):
    base = bnk * 0x8000
    end = base + 0x8000
    local = []
    for i in range(base, end - 1):
        v = d[i] | (d[i + 1] << 8)
        if v in vals and v in (LO + 32 * k for k in range(24)):
            local.append((i, v))
    if local:
        # agrupar en paginas
        pag = defaultdict(list)
        for i, v in local:
            pag[i & 0xFF00].append((i, v))
        print(f"\n  banco {bnk:02X}:")
        for p in sorted(pag):
            lst = sorted(pag[p])
            targets = ', '.join(f'${v:04X}' for _, v in lst)
            print(f"    ${r.offset_to_addr(lst[0][0]):06X}-"
                  f"${r.offset_to_addr(lst[-1][0]):06X}  {len(lst)} punteros")
            print(f"        {targets}")

print()
print("=" * 84)
print("4) ¿La copia del bank 02 se referencia desde $8E00-$8F00?")
print("=" * 84)
for i in range(0, len(d) - 1):
    v = d[i] | (d[i + 1] << 8)
    if 0x8E00 <= v <= 0x8F94:
        o = r.offset_to_addr(i)
        if i // 0x8000 in (0x01, 0x02, 0x03, 0x06, 0x07):
            k = (v - 0x8E00) // 32
            if 0 <= k < 24:
                pass
print("  (se integra en el barrido de abajo)")