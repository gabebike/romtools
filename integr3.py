"""
integr3.py - Enfoque correcto:范围内 barrido + subrutina ENFOCADA por、银行.

Diagnostico del intento anterior: mi "previa_limite" retrocedio en el fichero
y cruzo de banco (acababa en $013xxx leyendo $02BDxx). El error era de
enrutado, no de desensamblado.

Metodo robusto:
 1. Localizar la RUTINA que contiene un acceso, identificando su etiqueta por
    subrutinas脑子: los JSR a $xxxx within the same bank, y siguiendo el flujo
    de control hacia atras.
 2. En vez de eso, usar el hecho de que $1DA0/$1DA2 estan en WRAM: buscar
    el patron tipico de integracion
        LDA v ; CLC ; ADC pos ; STA pos      (pos += vel)
    o la subrutina que hace un MUL con una constante pequena.

Busqueda directa y sin heuristicas: una funcion de integracion TIENE que
contener ADC a memoria WRAM con destino que NO sea el origen. Contemos eso.
"""
from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom  # noqa: E402
from disasm import disasm_one  # noqa: E402

r = SNESMem = SNESRom(r"M:\win\Smash Tennis (Europe).sfc")
d = r.data

CODE_BANKS = (0x01, 0x02, 0x03, 0x06, 0x07)

#indices de WRAM 16-bit en los modos de memoria
MEM16 = ('m', 'm,x', 'm,y')


def wram(operand):
    if len(operand) == 2:
        v = operand[0] | (operand[1] << 8)
        return v if 0x0000 <= v < 0x2000 else None
    return None


# recolecta todas las instrucciones por banco/bloque de 0x40 bytes
instrucciones = defaultdict(list)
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
        instrucciones[bnk].append((off, ins))
        if ins.op in (0xC2, 0xE2):
            m = 1 if (ins.flags_after >> 5) & 1 else 0
            x = 1 if (ins.flags_after >> 4) & 1 else 0
        off += ins.size

print("=" * 80)
print("PATRON DE INTEGRACION:  X = ADC $dest ; $dest = ADC $orig")
print("  (posicion += velocidad, tipico de un integrador Euler)")
print("=" * 80)
cand = []
for bnk, lst in instrucciones.items():
    for i, (off, ins) in enumerate(lst):
        if ins.mnemo != 'ADC' or ins.mode not in MEM16:
            continue
        dest = wram(ins.operand)
        if dest is None or dest >= 0x1D00:
            continue
        # los 6 siguientes: alguno debe escribir en dest y leer otro
        for j in range(i + 1, min(i + 7, len(lst))):
            o2, i2 = lst[j]
            if i2.mnemo == 'STA' and i2.mode in MEM16 and wram(i2.operand) == dest:
                # y el ADC debe venir de una carga a A previa desde otra var
                origen = None
                for k in range(max(0, i - 5), i):
                    ok_, ik = lst[k]
                    if ik.mnemo in ('LDA', 'LDY', 'LDX') and ik.mode in MEM16:
                        v = wram(ik.operand)
                        if v is not None and v != dest:
                            origen = v
                if origen is not None and abs(dest - origen) <= 0x60:
                    cand.append((bnk, off, dest, origen))
                    break

print(f"  candidatos: {len(cand)}\n")
# agrupar por bloque de 0x20 bytes y mostrar los mas densos
bloq = defaultdict(list)
for bnk, off, dest, origen in cand:
    bloq[(bnk, off & ~0x1F)].append((off, dest, origen))

top = sorted(bloq.items(), key=lambda kv: -len(kv[1]))[:18]
for (bnk, base), lst in top:
    ini = r.offset_to_addr(base)
    fin = r.offset_to_addr(base + 0x20)
    print(f"  banco {bnk:02X}  ${ini:06X}-${fin:06X}   "
          f"{len(lst)} pares pos/vel")
    for off, dest, origen in lst[:6]:
        print(f"      ${r.offset_to_addr(off):06X}   "
              f"${origen:04X} -> ${dest:04X}")
    if len(lst) > 6:
        print(f"      ... y {len(lst)-6} mas")

print()
print("=" * 80)
print("PATRON DE ACELERACION:  ADC con inmediato pequeno tras MUL, o")
print("  ADC #$const seguido de STA a WRAM (gravedad)")
print("=" * 80)
gravedad = []
for bnk, lst in instrucciones.items():
    for i, (off, ins) in enumerate(lst):
        if ins.mnemo == 'ADC' and ins.mode == 'imm':
            val = ins.operand[0] | (ins.operand[1] << 8) if len(ins.operand) == 2 \
                else ins.operand[0]
            sv = val - 0x10000 if val & 0x8000 else val
            if 0 < abs(sv) <= 0x80:
                for j in range(i + 1, min(i + 4, len(lst))):
                    o2, i2 = lst[j]
                    if i2.mnemo == 'STA' and i2.mode in MEM16:
                        v = wram(i2.operand)
                        if v is not None and 0x1D00 <= v < 0x1DC0:
                            gravedad.append((bnk, off, sv, v))
                        break
print(f"  candidatos a gravedad sobre $1Dxx: {len(gravedad)}")
for bnk, off, val, dest in gravedad[:30]:
    print(f"      banco {bnk:02X}  ${r.offset_to_addr(off):06X}  "
          f"ADC #{val if val >= 0 else val}  -> ${dest:04X}")