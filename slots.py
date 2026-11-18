"""
slots.py - Los slots de trabajo $0108-$0124 de la pelota: su funcion y consumidores.

Ya sabemos que $0110-$0116 son 4 slots de posicion. Falta:
 1. Que mas hay en el bloque $0100-$0130 (posicion, velocidad, flags...).
 2. Quien los escribe durante el rally -> ahi esta la integracion.

Voy a mapear TODO el bloque $0100-$0130 por patron de uso y luego a los
consumidores densos.
"""
from __future__ import annotations

import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom  # noqa: E402
from disasm import disasm_one  # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

MEM16 = ('m', 'm.x', 'm.y')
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
            if 0x0100 <= v < 0x0130:
                idx = 'Y' if ins.mode.endswith(',y') else ('X' if ins.mode.endswith(',x') else '-')
                usos[v].append({'bank': bnk, 'addr': ins.addr, 'ins': ins,
                                'idx': idx, 'mnemo': ins.mnemo})
        if ins.op in (0xC2, 0xE2):
            m = 1 if (ins.flags_after >> 5) & 1 else 0
            x = 1 if (ins.flags_after >> 4) & 1 else 0
        off += ins.size

print("=" * 90)
print("MAPA DEL BLOQUE $0100-$012F  (slots de la pelota)")
print("=" * 90)
print(f"{'dir':<8} {'n':>3}  {'idx':<14} {'escritos':<9} operaciones")
for v in sorted(usos):
    lst = usos[v]
    idxs = Counter(u['idx'] for u in lst)
    ops = Counter(u['mnemo'] for u in lst)
    esc = sum(1 for u in lst if u['mnemo'] in ('STA', 'STZ', 'STX', 'STY'))
    idxs_s = ','.join(f'{k}:{n}' for k, n in idxs.most_common(3))
    ops_s = ' '.join(f'{k}x{n}' for k, n in ops.most_common(4))
    print(f"  ${v:04X}  {len(lst):>3}  {idxs_s:<14} {esc:<9} {ops_s}")

print()
print("=" * 90)
print("LOS 10 MAS USADOS, CON SUS RUTINAS (bloques de 0x40)")
print("=" * 90)
top = sorted(usos.items(), key=lambda kv: -len(kv[1]))[:10]
for v, lst in top:
    pag = defaultdict(int)
    for u in lst:
        pag[(u['bank'], u['addr'] & ~0x3F)] += 1
    dens = sorted(pag.items(), key=lambda kv: -kv[1])[:4]
    print(f"\n  ${v:04X}  ({len(lst)} accesos)")
    for (bnk, base), n in dens:
        print(f"     banco {bnk:02X}  ${r.offset_to_addr(base):06X}"
              f"-${r.offset_to_addr(base+0x40):06X}   {n}")

print()
print("=" * 90)
print("CANDIDATOS A VELOCIDAD: escrituras precedidas de CLC/MUL")
print("=" * 90)
# una velocidad se actualiza con  v += a*t  o  v = tabla[idx]. Buscamos
# secuencias STA $xxxxxx (16 bits) con valor de 8 bits movido a 16.
for bnk in CODE_BANKS:
    base = bnk * 0x8000
    end = base + 0x8000
    off = base
    m, x = 1, 1
    ult: list = []
    while off < end:
        ins = disasm_one(d, off, r.offset_to_addr(off), m, x)
        if ins is None:
            off += 1
            continue
        ult.append((off, ins))
        if len(ult) > 10:
            ult.pop(0)
        if ins.mnemo == 'STA' and len(ins.operand) == 2 and ins.mode in MEM16:
            v = ins.operand[0] | (ins.operand[1] << 8)
            if 0x0100 <= v < 0x0130:
                # mira 3 atras: ADC o MUL?
                prev = [(o2, i2) for o2, i2 in ult[:-1]][-4:]
                ctx = [i2.mnemo for _, i2 in prev]
                if 'MUL' in ctx or 'AND' in ctx or 'LSR' in ctx or 'ASL' in ctx:
                    o2 = r.to_offset(ins.addr)
                    raw = d[o2:o2+ins.size].hex(' ')
                    print(f"  banco {bnk:02X}  ${ins.addr:06X}  {raw:<9} "
                          f"{ins.text}   ctx: {' '.join(ctx)}")
        if ins.op in (0xC2, 0xE2):
            m = 1 if (ins.flags_after >> 5) & 1 else 0
            x = 1 if (ins.flags_after >> 4) & 1 else 0
        off += ins.size