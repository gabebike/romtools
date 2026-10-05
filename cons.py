"""
cons.py - Los consumidores densos de los slots de la pelota ($05AExx, $05Exx,
$05Fxxx). Todas las rutinas densas estan en esa zona de bank 02 -> es el
MODULO DE SIMULACION. Vamos a desensamblarla completa, en orden.

Zona de interes: $05AE00-$05F600 (2.5 KB). Entramos por limites reales.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom  # noqa: E402
from disasm import disasm_one  # noqa: E402

r = SNESRom(r"M:\win\Smash Tennis (Europe).sfc")
d = r.data

MEM16 = ('m', 'm.x', 'm.y')
RET = {0x60, 0x6B, 0x40}

INI, FIN = 0x05AE00, 0x05F600


def marcar(ins):
    if len(ins.operand) == 2 and ins.mode in MEM16:
        v = ins.operand[0] | (ins.operand[1] << 8)
        if 0x0100 <= v < 0x0130:
            return f'   << SLOT ${v:04X}'
        if 0x1D80 <= v < 0x1DC0:
            return f'   << PELOTA ${v:04X}'
    if ins.mnemo in ('JSR', 'JMP') and len(ins.operand) == 2:
        t = ins.operand[0] | (ins.operand[1] << 8)
        if INI <= t < FIN:
            return f'   >>> RUTINA $05{t-0x8000:04X}'
    return ''


print("=" * 86)
print("MODULO DE SIMULACION: $05AE00-$05F600 desensamblado por funciones")
print("=" * 86)

off = r.to_offset(INI)
fin = r.to_offset(FIN)
m, x = 1, 1
prev_ret = True
nfun = 0
while off < fin:
    ins = disasm_one(d, off, r.offset_to_addr(off), m, x)
    if ins is None:
        off += 1
        continue
    # nuevo limite de instruccion tras un RET -> imprime separador
    if prev_ret:
        nfun += 1
        print()
        print(f"  --- funcion {nfun} @ ${ins.addr:06X} ---")
        prev_ret = False
    o = r.to_offset(ins.addr)
    raw = d[o:o + ins.size].hex(' ')
    print(f"  {ins.addr:06X}  {raw:<9}  {ins.text}{marcar(ins)}")
    if ins.op in RET:
        prev_ret = True
    if ins.op in (0xC2, 0xE2):
        m = 1 if (ins.flags_after >> 5) & 1 else 0
        x = 1 if (ins.flags_after >> 4) & 1 else 0
    off += ins.size