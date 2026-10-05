"""
ballphys.py - La fisica de la pelota.

Pista decisiva: el dispatcher de $018D26-$018D4A calcula un indice de 0..23
(y un offset de sprite $3C/$40) a partir de $1094,Y y $108E,Y con mascaras
$30 y $01, mas una comprobacion de rango $00D8..$011C. Ese es el indice de
la tabla de 24 golpes: el juego elige el golpe por flags de estado, no por
boton. El dispatcher real esta justo despues, en $018D6F.

Localizamos ahora:
 1. La rutina que usa $018D85 como dispatch ($018D6F: JSL banco largo).
 2. El codigo que escribe en $1094 / $108E -> de donde sale el tipo de golpe.
 3. La rutina de integracion: buscar multiplicaciones y acumulaciones sobre
    un bloque de 3 o 4 variables 16-bit (pos, vel) en WRAM.
"""
from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom  # noqa: E402
from disasm import disasm_range, disasm_one  # noqa: E402

r = SNESRom(r"M:\win\Smash Tennis (Europe).sfc")
d = r.data


def dump(addr: int, n: int, title: str):
    print()
    print("=" * 78)
    print(f"{title}   [{addr:06X} ..]")
    print("=" * 78)
    ins = disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(addr), n)
    for i in ins:
        o = r.to_offset(i.addr)
        raw = d[o:o + i.size].hex(' ')
        extra = ''
        if i.mode in ('m', 'm,x', 'm,y', 'd', 'd,x', 'd,y') and len(i.operand) == 2:
            v = i.operand[0] | (i.operand[1] << 8)
            if 0x1000 <= v < 0x1400:
                extra = f'   << WRAM ${v:04X}'
            elif 0x8D80 <= v <= 0x90B5:
                extra = '   << TABLA DE GOLPES'
        print(f"  {i.addr:06X}  {raw:<9}  {i.text}{extra}")


# --- 1. La rutina de dispatch (JSL largo en $018D6F) --------------------
dump(0x018D4A, 30, "DISPATCH: setup del puntero a la cadena del golpe")

# --- 2. Quien escribe $1094 / $108E ------------------------------------
print()
print("=" * 78)
print("ESCRITURAS a $108E-$109F (estado de jugador/golpe)")
print("=" * 78)
for bnk in (0x00, 0x01, 0x02, 0x03, 0x06, 0x07, 0x09, 0x0A, 0x0B, 0x0C,
            0x0D, 0x0E, 0x0F):
    base = bnk * 0x8000
    end = base + 0x8000
    off = base
    m, x = 1, 1
    while off < end:
        ins = disasm_one(d, off, r.offset_to_addr(off), m, x)
        if ins is None:
            off += 1
            continue
        if ins.mode in ('m', 'm,x', 'm,y') and len(ins.operand) == 2:
            v = ins.operand[0] | (ins.operand[1] << 8)
            if 0x108E <= v <= 0x109F:
                print(f"  {ins.addr:06X}  {ins.text:<18}  escribe ${v:04X}")
        if ins.op in (0xC2, 0xE2):
            m = 1 if (ins.flags_after >> 5) & 1 else 0
            x = 1 if (ins.flags_after >> 4) & 1 else 0
        off += ins.size

# --- 3. Firmas de integracion: MUL/DIV + ADC sobre WRAM ----------------
print()
print("=" * 78)
print("3) POSIBLES NUCLEOS DE INTEGRACION (MUL/DIV/ADC sobre WRAM)")
print("=" * 78)
print("   Buscamos: JSR/JSL a subrutinas + bloque con ADC a memoria WRAM")
MUL = ('MUL', 0x0A, 0x22, 0x42, 0x62)
for bnk in (0x01, 0x02, 0x06, 0x07):
    base = bnk * 0x8000
    end = base + 0x8000
    off = base
    m, x = 1, 1
    ventana = []
    while off < end:
        ins = disasm_one(d, off, r.offset_to_addr(off), m, x)
        if ins is None:
            off += 1
            continue
        ventana.append((off, ins))
        if len(ventana) > 60:
            ventana.pop(0)
        if ins.mnemo in ('MUL', 'DIV') and ins.mode == 'acc':
            adcs = sum(1 for _, k in ventana
                       if k.mnemo in ('ADC', 'SBC') and k.mode in ('m', 'm,x', 'm,y'))
            if adcs >= 2:
                ini = ventana[0][1].addr
                fin = ventana[-1][1].addr
                wrms = sorted({(k.operand[0] | (k.operand[1] << 8))
                               for _, k in ventana
                               if k.mnemo in ('ADC', 'SBC', 'LDA', 'STA')
                               and k.mode in ('m', 'm,x', 'm,y') and len(k.operand) == 2
                               and 0x0100 <= (k.operand[0] | (k.operand[1] << 8)) < 0x2000})
                if wrms:
                    print(f"  ${ini:06X}-${fin:06X}  {ins.mnemo} con {adcs} ADC, "
                          f"WRAM: {' '.join(f'${v:04X}' for v in wrms[:8])}")
        if ins.op in (0xC2, 0xE2):
            m = 1 if (ins.flags_after >> 5) & 1 else 0
            x = 1 if (ins.flags_after >> 4) & 1 else 0
        off += ins.size