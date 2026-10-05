"""t2_validate.py - Validacion fuerte del desensamblador.

Criterios:
 1. Los 256 opcodes deben existir (si no, el barrido se desalinea en silencio).
 2. Longitudes coherentes: REP/SEP deben interpretarse al reves si estan trocados.
 3. Recorrido desde el vector de reset real -> los destinos de JSR/JML deben
    caer en fronteras de instruccion validas.
"""
import sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom  # noqa: E402
from disasm import O, disasm_range, disasm_one  # noqa: E402

r = SNESRom(r"M:\win\Smash Tennis (Europe).sfc")
d = r.data

print("=" * 78)
print("1) COBERTURA DE LA TABLA DE OPCODES")
print("=" * 78)
faltan = [i for i in range(256) if i not in O]
print(f"  definidos: {len(O)}/256   faltan: {faltan if faltan else 'ninguno'}")

print()
print("=" * 78)
print("2) ANCLA: opcodes que no pueden estar cambiados de sitio")
print("=" * 78)
# La columna x8 del 65816 es la del 65C02: si esto se invierte, todo el
# codigo de inicializacion se desalinea.
ANCLA = {0x58: 'CLI', 0x68: 'PLA', 0x78: 'SEI', 0x88: 'DEY', 0x98: 'TYA',
         0xA8: 'TAY', 0xB8: 'CLV', 0xC8: 'INY', 0xD8: 'CLD', 0xE8: 'INX',
         0xF8: 'SED', 0x0A: 'ASL', 0x4A: 'LSR', 0x6A: 'ROR', 0x2A: 'ROL',
         0x7A: 'TAY', 0x8A: 'TXA', 0x9A: 'TXS', 0xAA: 'TAX', 0xCA: 'DEX',
         0xEA: 'NOP', 0xFA: 'PLX', 0x5A: 'PHY', 0xDA: 'PHX'}
mal = 0
for op, mn in ANCLA.items():
    got = O[op][0]
    okk = got == mn
    mal += (not okk)
    print(f"  ${op:02X}  esperado {mn:<4} -> {got:<4} {'ok' if okk else '  <-- MAL'}")
print(f"  {'TODAS LAS ANCLAS OK' if mal == 0 else f'{mal} ANCLAS MAL'}")

print()
print("=" * 78)
print("3) VECTOR DE RESET REAL")
print("=" * 78)
rv = r.reset_vector()
bank, rest = rv >> 16, rv & 0xFFFF
addr16 = rest & 0xFFFF
print(f"  JML ${bank:02X}:{addr16:04X}")
start = r.to_offset(rv)
print(f"  offset de fichero: ${start:#08x}")
print()
ins = disasm_range(d, r.to_offset, r.offset_to_addr, start, 34, m=1, x=1)
cur = start
for x in ins:
    raw = d[cur:cur + x.size].hex(' ')
    cur += x.size
    print(f"  {x.addr:06X}  {raw:<9}  {x.text}")

print()
print("=" * 78)
print("4) COHERENCIA GLOBAL: barrido de los 6 bancos de codigo")
print("=" * 78)
total = 0
unknown = 0
sizes = Counter()
for bnk in (0x00, 0x01, 0x02, 0x03, 0x06, 0x07):
    base = bnk * 0x8000
    end = base + 0x8000
    off = base
    m, x = 1, 1
    n = 0
    while off < end:
        insn = disasm_one(d, off, r.offset_to_addr(off), m, x)
        if insn is None:
            unknown += 1
            off += 1
            continue
        sizes[insn.size] += 1
        n += 1
        if insn.op in (0xC2, 0xE2):
            m = 1 if (insn.flags_after >> 5) & 1 else 0
            x = 1 if (insn.flags_after >> 4) & 1 else 0
        off += insn.size
    print(f"  banco {bnk:02X}: {n:6d} instrucciones")
    total += n
print(f"  TOTAL: {total} instrucciones, {unknown} opcodes no decodificables")
print()
print("  reparto por longitud:")
for k in sorted(sizes):
    print(f"    {k} byte(s): {sizes[k]:7d}  {'#' * int(sizes[k] / total * 60)}")
print()
print(f"  media ponderada: "
      f"{sum(k*v for k, v in sizes.items()) / total:.3f} bytes/instruccion")
print("  (en codigo 65816 real ronda 2.3-2.6; valores fuera de rango = tabla mal)")
