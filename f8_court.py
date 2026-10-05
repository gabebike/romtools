"""f8_court.py - Constantes de pista: routine COURT CHECK y bloque $1D00-$1D40.

La rutina vista en $028500 hace:
    LDY #$0654 / JSR $8C31 / LDA $1D34 / LDY #$0632 / JSR $8C31 / ...
Es decir, lee constantes de $1Dxx y las pinta en pantalla -> son las
coordenadas de las lineas de la pista.
"""
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom  # noqa: E402

ROM = r"M:\win\Smash Tennis (Europe).sfc"
r = SNESRom(ROM)
d = r.data

OPC = {  # subrutinas de carga de 16 bits desde $1Dxx
    'AD': 'LDA', 'BD': 'LDA', 'AE': 'LDX', 'BE': 'LDX',
    '8D': 'STA', '9D': 'STA', '8E': 'STX', '9E': 'STX',
    'AF': 'LDA', 'BF': 'LDA',
}
ZERO = {0xAF: 'LDA', 0xBF: 'LDA', 0xA0: 'LDY', 0xA2: 'LDX',
        0xA9: 'LDA', 0xAA: 'TAX', 0xA8: 'TAY', 0x8D: 'STA', 0x9D: 'STA'}

print("=" * 86)
print("A) RUTINA COURT CHECK completa (bank 02, $028500-$028620)")
print("=" * 86)
off = 0x10000 + (0x8500 - 0x8000)
rows = []
i = off
end = 0x10000 + (0x8640 - 0x8000)
while i < end:
    op = d[i]
    if op in OPC and d[i + 2] == 0x1D:
        rows.append((i, f"{OPC[op]} ${d[i+1]:02X}{d[i+2]:02X}"))
        i += 3
    elif op in ZERO and d[i + 2] == 0x1D:
        rows.append((i, f"{ZERO[op]} ${d[i+1]:02X}{d[i+2]:02X}  (abs, largo)"))
        i += 3
    else:
        i += 1
for a, t in rows:
    print(f"  {r.offset_to_addr(a):06X}   {t}")

print()
print("=" * 86)
print("B) TODAS las referencias a $1Dxx en todo el ROM (contexto de 2 bytes)")
print("=" * 86)
from collections import Counter
refs = Counter()
ctx = {}
for i in range(0, len(d) - 3):
    if d[i + 2] == 0x1D and d[i + 1] not in (0x00,) and d[i] in (
            0xAD, 0xBD, 0xAE, 0xBE, 0x8D, 0x9D, 0x8E, 0x9E, 0xAF, 0xBF, 0xCF, 0xDF):
        tgt = 0x1D00 | d[i + 1]
        refs[tgt] += 1
        ctx.setdefault(tgt, []).append(r.offset_to_addr(i))
for tgt in sorted(refs):
    addrs = ctx[tgt]
    banks = sorted({a >> 16 for a in addrs})
    print(f"  ${tgt:04X}  x{refs[tgt]:<4} bancos {[f'{b:02X}' for b in banks]}  "
          f"primera en {addrs[0]:06X}")

print()
print("=" * 86)
print("C) BLOQUE $1D00-$1D40 leido como 16-bit signed (posibles coordenadas)")
print("=" * 86)
b1 = 0x1D00
for lo in range(0x00, 0x40, 2):
    off = 0x1D00 + lo
    v = int.from_bytes(d[off:off + 2], 'little')
    sv = v - 0x10000 if v & 0x8000 else v
    n = refs.get(0x1D00 + lo, 0)
    bar = '*' * min(n, 40)
    print(f"  $1D{lo:02X}  {v:5d}  signed {sv:7d}   refs={n:<4} {bar}")
