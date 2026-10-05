"""
wr.py - Mapa de WRAM por analisis de referencias cruzadas.

Pregunta: ¿que hay en $1D80-$1DC0? No puedo leerlo del ROM (es WRAM), pero
puedo inferir la funcion de cada byte por COMO se usa.

Estrategia: para cada direccion del rango, cuento los accesos y la forma del
operando. $1DA0 con 11 accesos y $1DA2 con 12 son las mas usadas. Ademas,
mirar si se usan con indice Y (arrays por jugador) es la pista clave: la
pelota en 4 jugadores necesita un array.

Voy a clasificar cada acceso por patron de uso para deducir el tipo.
"""
from __future__ import annotations

import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom  # noqa: E402
from disasm import disasm_one  # noqa: E402

r = SNESRom(r"M:\win\Smash Tennis (Europe).sfc")
d = r.data

MEM16 = ('m', 'm,x', 'm,y')
CODE_BANKS = (0x01, 0x02, 0x03, 0x06, 0x07, 0x09, 0x0A, 0x0B, 0x0C, 0x0D, 0x0E, 0x0F)

usos = defaultdict(list)
for bnk in CODE_BANKS:
    base = bnk * 0x8000
    end = base + 0x8000
    off = base
    m, x = 1, 1
    while off < end:
        ins = disasm_one(d, off, r.offset_to_addr(off), m, x)
        if ins is None:
            off += 1
            continue
        if ins.mode in MEM16 and len(ins.operand) == 2:
            v = ins.operand[0] | (ins.operand[1] << 8)
            if 0x1D00 <= v < 0x1E00:
                # el byte final de un par indica array (X/Y) o escalar
                idx = 'Y' if ins.mode.endswith(',y') else ('X' if ins.mode.endswith(',x') else '-')
                # el bit bajo de la direccion dice par/impar -> byte vs palabra
                paridad = v & 1
                usos[v].append((bnk, ins, idx, paridad))
        if ins.op in (0xC2, 0xE2):
            m = 1 if (ins.flags_after >> 5) & 1 else 0
            x = 1 if (ins.flags_after >> 4) & 1 else 0
        off += ins.size

print("=" * 96)
print("MAPA DE $1D00-$1E00: como se usa cada direccion")
print("=" * 96)
print(f"{'dir':<8} {'n':>3}  {'idx':<12} {'par':<4} operaciones")
for v in sorted(usos):
    lst = usos[v]
    idxs = Counter(i for _, _, i, _ in lst)
    par = v & 1
    ops = Counter(ins.mnemo for _, ins, _, _ in lst)
    idxs_s = ','.join(f'{k}:{n}' for k, n in idxs.most_common())
    ops_s = ' '.join(f'{k}x{n}' for k, n in ops.most_common(4))
    print(f"  ${v:04X}  {len(lst):>3}  {idxs_s:<12} {'par' if par else 'impar':<4} {ops_s}")

print()
print("=" * 96)
print("HIPOTESIS: los indices Y indican ARRAYS (por jugador / por lado)")
print("=" * 96)
for v in sorted(usos):
    lst = usos[v]
    nY = sum(1 for _, _, i, _ in lst if i == 'Y')
    if nY >= 2:
        print(f"  ${v:04X}  {nY} accesos con indice Y  "
              f"-> probablemente array, elemento #{v & 1} de una estructura")

print()
print("=" * 96)
print("BUSQUEDA DE LA ESTRUCTURA DE LA PELOTA: pares consecutivos")
print("=" * 96)
print("  Buscamos pares (addr, addr+1) o (addr, addr+2) ambos con accesos,")
print("  que es la firma de (x,y) o (pos,vel) en variables separadas.\n")
sorted_v = sorted(usos)
pares = []
for i, v in enumerate(sorted_v):
    for paso, nombre in ((1, 'bytes adyacentes'), (2, 'x16 Words adyacentes'),
                         (4, 'x32 Words adyacentes')):
        if v + paso in usos:
            lv, lu = len(usos[v]), len(usos[v + paso])
            if lv >= 3 and lu >= 3:
                pares.append((lv + lu, v, v + paso, paso, nombre))
pares.sort(reverse=True)
for tot, a, b, paso, nombre in pares[:20]:
    print(f"  ${a:04X} + ${b:04X}  ({nombre})   accesos {len(usos[a])} + {len(usos[b])} = {tot}")