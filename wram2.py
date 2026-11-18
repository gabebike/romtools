"""
wram2.py - Direcciones WRAM que referencia el codigo de un banco concreto.

Sirve para acotar donde puede vivir la pelota: si la fisica esta en el
bank 02 (donde esta la rutina $02F72C de inicializacion), entonces las
direcciones WRAM que ese banco toca son las candidatas.
"""
from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom  # noqa: E402
from disasm import disasm_one  # noqa: E402

rom = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = rom.data

BANCOS = [int(a, 16) for a in (sys.argv[1:] or ['02'])]
LO, HI = 0x0000, 0x1FFF

# 1) Barrido lineal guardando (addr, mnemo, mode, valor)
print('desensamblando...', flush=True)
m = x = 1
off = 0
n = len(d)
registro = []
while off < n:
    a = rom.offset_to_addr(off)
    if (a & 0xFFFF) < 0x8000:
        m = x = 1
        off += 1
        continue
    ins = disasm_one(d, off, a, m, x)
    if ins is None:
        off += 1
        continue
    if ins.mode in ('m', 'm,x', 'm.y'):
        v = int.from_bytes(ins.operand, 'little')
        if LO <= v <= HI:
            registro.append((a, ins.mnemo, ins.mode, v, ins.text))
    if ins.op in (0xC2, 0xE2):
        m = 1 if (ins.flags_after >> 5) & 1 else 0
        x = 1 if (ins.flags_after >> 4) & 1 else 0
    off += ins.size

print(f'  referencias a $0000-$1FFF: {len(registro)}\n')

for banco in BANCOS:
    sel = [r for r in registro if ((r[0] >> 16) & 0x7F) == banco]
    if not sel:
        print(f'banco {banco:02X}: sin referencias')
        continue
    print('=' * 78)
    print(f'BANCO {banco:02X}: {len(sel)} referencias a WRAM banco 0')
    print('=' * 78)
    por_dir = defaultdict(list)
    for a, mn, mode, v, txt in sel:
        por_dir[v].append((a, mn, txt))
    for v in sorted(por_dir):
        items = por_dir[v]
        ops = sorted({mm for _, mm, _ in items})
        donde = ', '.join(f'${a:06X}' for a, _, _ in items[:4])
        print(f'  ${v:04X}  x{len(items):<3d} ops={"/".join(ops):<18} {donde}')
    print()

# Bloques contiguos de direcciones referenciadas por el banco 02
print('=' * 78)
print('BLOQUES contiguos en $0000-$1FFF referenciados por el banco 02')
print('=' * 78)
dirs = sorted({r[3] for r in registro if ((r[0] >> 16) & 0x7F) in BANCOS})
bloque = []
for a in dirs:
    if bloque and a == bloque[-1] + 2:
        bloque.append(a)
    else:
        if bloque:
            print(f'  ${bloque[0]:04X}-${bloque[-1]+1:04X}  ({len(bloque)} palabras)')
        bloque = [a]
if bloque:
    print(f'  ${bloque[0]:04X}-${bloque[-1]+1:04X}  ({len(bloque)} palabras)')
