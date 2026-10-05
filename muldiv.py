"""
muldiv.py - Localizar la fisica y los hitboxes por el multiplicador de
hardware de la SNES.

POR QUE ESTE METODO (y por que los anteriores fallaron):

La SNES tiene multiplicador/divisor por hardware:
    $4206/$4207  = multiplicando (8x8 -> 16, o 8x16 -> 32)
    $4212/$4213  = multiplicador B
    $4214/$4215  = resultado / dividendo
    $4216/$4217  = DIV cociente y resto

Cg toda fisica que implique drag, Magnus, restitucion o una distancia
(para el hitbox de la raqueta) TIENE que pasar por ahi. En 1 MB de ROM solo
hay unos cientos de escrituras a esos registros. Ese es un embudo diminuto,
al contrario que buscar "algo que toca WRAM $1Dxx" (que es todo).

Ademas los previos intentos fallaron porque:
  - el mapa de WRAM venia de barrido lineal (falsos positivos)
  - el CFG usaba indices de banco donde debia usar bancos logicos

Aqui NO hay CFG: buscamos bytes, y luego verificamos la alineacion de forma
local.
"""
from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom  # noqa: E402
from disasm import O, LEN, disasm_one, BIT_M, BIT_X  # noqa: E402

MIN_RUN = 12
r = SNESRom(r"M:\win\Smash Tennis (Europe).sfc")
d = r.data

# registros de la ALU de la SNES
ALU = {
    0x4200: 'NMITIMEN',
    0x4201: 'WRMPYA/NMI',
    0x4202: 'WRMPYB',
    0x4203: 'HTIMEL',
    0x4204: 'HTIMEH',
    0x4205: 'VCOUNT',
    0x4206: 'MULA/MULB',
    0x4207: 'MULAH/MULBH',
    0x4208: 'DIVL',
    0x4209: 'DIVH',
    0x420A: 'HDMAEN',
    0x420B: 'HDMA5',
    0x420C: 'HDMA1',
    0x420D: 'HDMA2',
    0x420E: 'HDMA3',
    0x420F: 'HDMA4',
    0x4210: 'MULC/HDMA0',
    0x4211: 'RDNMI',
    0x4212: 'MULBR',
    0x4213: 'MULX1',
    0x4214: 'DIVBR',
    0x4215: 'DIVX1',
    0x4216: 'DIVC/STAT77',
    0x4217: 'DIVS',
}
# solo los que importan para matematicas
MATH = (0x4206, 0x4207, 0x4208, 0x4209, 0x4212, 0x4213, 0x4214, 0x4215,
        0x4216, 0x4217, 0x4210)


def off_of_log(log: int) -> int:
    b = (log >> 16) & 0x7F
    a = log & 0xFFFF
    if a < 0x8000:
        a += 0x8000
    return b * 0x8000 + (a - 0x8000)


def log_of(off: int) -> int:
    b = off // 0x8000
    a = 0x8000 + (off % 0x8000)
    return (b << 16) | a


# ---------------------------------------------------- filtro de relleno
print("detectando relleno...", flush=True)
filler = bytearray(len(d))
i = 0
while i < len(d):
    v = d[i]
    j = i
    while j < len(d) and d[j] == v:
        j += 1
    if (j - i) >= MIN_RUN:
        for k in range(i, j):
            filler[k] = 1
    i = j
print(f"  {sum(filler):,} bytes de relleno")

# ---------------------------------------------------- buscar escrituras
# STA abs = 8D lo hi ; STA abs,X = 9E lo hi ; STX/STY absolutos
print("\nbuscando escrituras a la ALU de hardware...", flush=True)
hits = []
for off in range(0, len(d) - 3):
    if filler[off]:
        continue
    op = d[off]
    if op not in (0x8D, 0x9E, 0x8C, 0x9C, 0x8E, 0x8F):
        continue
    v = d[off + 1] | (d[off + 2] << 8)
    if v in ALU:
        hits.append((off, v, op))

print(f"  {len(hits)} escrituras totales a registros $42xx")
por_banco = defaultdict(int)
for off, v, op in hits:
    por_banco[off // 0x8000] += 1
print(f"  por banco: {dict(sorted(por_banco.items()))}")

mat = [(o, v) for o, v, op in hits if v in MATH]
print(f"  {len(mat)} escrituras a registros MATEMATICOS "
      f"($4206-$4217)")

# ---------------------------------------------------- agrupar por zona
print()
print("=" * 80)
print("AGRUPACION: las rutinas de fisica hacen varios MUL seguidos,")
print("no uno suelto. Buscamos zonas con >= 4 escrituras matematicas")
print("dentro de 64 bytes.")
print("=" * 80)
zonas = defaultdict(list)
for o, v in mat:
    zonas[(o // 0x8000, o & ~0x3F)].append((o, v))

cands = []
for (bnk, base), lst in zonas.items():
    if len(lst) >= 4:
        cands.append((len(lst), bnk, base, sorted(lst)))
cands.sort(reverse=True)
print(f"\n  {len(cands)} zonas con >= 4 accesos a la ALU\n")
for n, bnk, base, lst in cands[:30]:
    regs = ' '.join(f'${v:04X}' for _, v in lst)
    print(f"  banco {bnk:02X}  {log_of(base):06X}  {n} accesos   {regs}")

# ---------------------------------------------------- constantes de gravedad
print()
print("=" * 80)
print("CONSTANTES SOSPECHOSAS DE GRAVEDAD / DRAG en banco logico 0x00-0x0F")
print("=" * 80)
print("  En 16.16: 9.81 = 0x000A,  gravity tipica 0x0080..0x0400 por frame")
print("  Buscamos LDA #imm16 con valor en 0x0080..0x0800")
cands2 = []
for off in range(0, 16 * 0x8000 - 3):
    if filler[off]:
        continue
    op = d[off]
    if op not in (0xA9, 0x69, 0xC9):
        continue
    v = d[off + 1] | (d[off + 2] << 8)
    if 0x0080 <= v <= 0x0800:
        cands2.append((off, v, op))
print(f"  {len(cands2)} candidatos")