"""
ball.py - Localizacion del estado de la pelota y de las rutinas que lo tocan.

Metodo: no buscamos "la rutina de la pelota" (seria adivinar), sino que:
 1. Localizamos todas las instrucciones que leen/escriben $1Dxx (el bloque
    donde vive el estado segun el barrido previo).
 2. Para cada una, obtenemos el contexto: que rutina la contiene, si es parte
    de una tabla de dispatch, y que otras variables WRAM toca.
 3. Agrupamos por "firmas" para identificar la rutina de integracion.
"""
from __future__ import annotations

import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom  # noqa: E402
from disasm import disasm_one, LEN, O  # noqa: E402

r = SNESRom(r"M:\win\Smash Tennis (Europe).sfc")
d = r.data

# Modos que tocan una direccion de 2 bytes (16-bit). Si el byte alto es 0x1D
# o 0x7D, la direccion cae en el banco de WRAM/bancos bajos.
MEM16 = {'d', 'd,x', 'd,y', '(d,x)', '(d)', '(d),y', '[d]', '[d],y',
         'd,s', 'm', 'm,x', 'm,y'}


def scan_block(lo_addr: int = 0x1D00, hi_addr: int = 0x1E00) -> list[dict]:
    """Barrido lineal de los bancos de codigo registrando accesos a [lo,hi)."""
    out = []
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
            hit = None
            if ins.mode in MEM16 and len(ins.operand) == 2:
                v = ins.operand[0] | (ins.operand[1] << 8)
                if lo_addr <= v < hi_addr:
                    hit = v
            if hit is not None:
                out.append({'addr': ins.addr, 'ins': ins, 'target': hit,
                            'bank': bnk, 'off': off})
            if ins.op in (0xC2, 0xE2):
                m = 1 if (ins.flags_after >> 5) & 1 else 0
                x = 1 if (ins.flags_after >> 4) & 1 else 0
            off += ins.size
    return out


print("=" * 80)
print("ACCESOS AL BLOQUE $1D00-$1E00 (estado de la pelota y amigos)")
print("=" * 80)
acc = scan_block()
print(f"total accesos: {len(acc)}\n")

by_target: dict[int, list[dict]] = defaultdict(list)
for a in acc:
    by_target[a['target']].append(a)

print(f"{'destino':<10} {'n':>4}  bancos")
for tgt in sorted(by_target, key=lambda t: -len(by_target[t])):
    lst = by_target[tgt]
    bks = sorted({a['bank'] for a in lst})
    print(f"  ${tgt:04X}   {len(lst):>4}  {[f'{b:02X}' for b in bks]}")

print()
print("=" * 80)
print("SUBRUTINAS: agrupamos accesos que caen en la misma pagina de 256 bytes")
print("=" * 80)
pag = defaultdict(list)
for a in acc:
    pag[a['addr'] & 0xFF00].append(a)
for p in sorted(pag, key=lambda k: -len(pag[k])):
    lst = pag[p]
    tg = sorted({a['target'] for a in lst})
    addrs = sorted(a['addr'] for a in lst)
    print(f"  pagina ${p:04X}  {len(lst):>3} accesos  "
          f"rango ${addrs[0]:06X}-${addrs[-1]:06X}")
    print(f"      targets: {' '.join(f'${t:04X}' for t in tg)}")
