"""
ball2.py - $1DA0 y $1DA2 no son la pelota. Son punteros a BANK.

Dato decisivo del mapa anterior:
  $1DA2  12 accesos:  STZ x10, INC x1, LDA x1
  $1DA0  11 accesos:  LDY x5,  STA x3, LDA x3

$1DA2 se pone a CERO 10 veces y se incrementa una: eso es un BANCO DE PAGINAS
de display, no una coordenada. $1DA0 se carga en Y 5 veces: es el primer
puntero de una estructura (p.ej. $1DA0 = origen, $1DA2 = longitud/pagina).

Y $1D00 (27 accesos, con indice Y) es la variable de estado mas usada del
bloque. Voy a:
 1. Ver los 27 accesos a $1D00 en contexto.
 2. Buscar la rutina que rellena $1DA0/$1DA2 (el STZ x10).
 3. Reconsiderar: la estructura $1D90..$1D9E tiene 8 words, todos con el
    patron STAx2/LDAx1 = (destino, origen). Eso parece una COPIA de 8
    parametros. ¿8 parametros de la pelota? -> rebote, drag, spin...
"""
from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom  # noqa: E402
from disasm import disasm_one  # noqa: E402

r = SNESRom(r"M:\win\Smash Tennis (Europe).sfc")
d = r.data

MEM16 = ('m', 'm.x', 'm.y')
CODE_BANKS = (0x01, 0x02, 0x03, 0x06, 0x07, 0x09, 0x0A, 0x0B, 0x0C, 0x0D, 0x0E, 0x0F)

print("=" * 84)
print("1) LOS 27 ACCESOS A $1D00 EN CONTEXTO")
print("=" * 84)
hits = []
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
            if v == 0x1D00:
                hits.append((bnk, off, ins))
        if ins.op in (0xC2, 0xE2):
            m = 1 if (ins.flags_after >> 5) & 1 else 0
            x = 1 if (ins.flags_after >> 4) & 1 else 0
        off += ins.size

for bnk, off, ins in sorted(hits, key=lambda h: h[1]):
    o = r.to_offset(ins.addr)
    raw = d[o:o + ins.size].hex(' ')
    print(f"  banco {bnk:02X}  ${ins.addr:06X}  {raw:<9} {ins.text}")

print()
print("=" * 84)
print("2) RUTINA DEL STZ $1DA2 (se pone a cero 10 veces)")
print("=" * 84)
stz = []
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
        if ins.mnemo == 'STZ' and len(ins.operand) == 2:
            v = ins.operand[0] | (ins.operand[1] << 8)
            if v == 0x1DA2:
                stz.append((bnk, ins.addr))
        if ins.op in (0xC2, 0xE2):
            m = 1 if (ins.flags_after >> 5) & 1 else 0
            x = 1 if (ins.flags_after >> 4) & 1 else 0
        off += ins.size

pag = defaultdict(list)
for bnk, a in stz:
    pag[(bnk, a & ~0x1F)].append(a)
for (bnk, base), lst in sorted(pag.items()):
    print(f"  banco {bnk:02X}  ${r.offset_to_addr(base):06X}-"
          f"${r.offset_to_addr(base+0x20):06X}   {len(lst)} STZ")

print()
print("=" * 84)
print("3) ESTRUCTURA $1D90-$1D9E: 8 words con patron (STA,LDA) = COPIA")
print("=" * 84)
# Volvemos a volcar $02F7xx desde un limite fiable: entramos en $02F750
# pero此前 vimos basura. Busquemos el RET previo en ESE banco.
from disasm import disasm_range
RET = {0x60, 0x6B, 0x40}
base_off = 0x02 * 0x8000
ini = r.to_offset(0x02F730)
# retroceder hasta justo despues de un RET
ini = r.to_offset(0x02F740)
lim = None
for i in range(ini, r.to_offset(0x02F6A0), -1):
    if d[i] in RET:
        lim = i + 1
        break
print(f"  limite previo en bank 02: ${r.offset_to_addr(lim):06X}")
for i in disasm_range(d, r.to_offset, r.offset_to_addr, lim, 50):
    o = r.to_offset(i.addr)
    raw = d[o:o + i.size].hex(' ')
    extra = ''
    if len(i.operand) == 2 and i.mode in MEM16:
        v = i.operand[0] | (i.operand[1] << 8)
        if 0x1D80 <= v < 0x1DC0:
            extra = f'   << $1D{v-0x1D80:02X}'
        elif 0x0100 <= v < 0x0200:
            extra = f'   << $01{v-0x100:02X}'
    print(f"  {i.addr:06X}  {raw:<9}  {i.text}{extra}")