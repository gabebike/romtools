"""campos_leidos.py - Histograma de lecturas LDA $00nn,X (BD nn 00) en los
bancos de codigo: que bytes del registro del personaje se leen y donde.

Es el complemento de lee_7e.py: ahi estaban las lecturas largas ($7E00nn,X);
esta es la via corta con DBR=$01 (lee la ROM en $01:8000+), que es la que usa
el init ($01A0E9 LDA $000D,X).
"""
from __future__ import annotations

import sys
from pathlib import Path
from collections import Counter, defaultdict

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom          # noqa: E402
from disasm import disasm_range   # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

CODE_BANKS = (0x00, 0x01, 0x02, 0x03, 0x06, 0x07, 0x08, 0x09, 0x0A, 0x0B,
              0x0C, 0x0D, 0x0E, 0x0F, 0x10, 0x11)

cnt = Counter()
hits = defaultdict(list)
i = 0
while True:
    i = d.find(b"\xbd", i)
    if i < 0:
        break
    if i + 3 <= len(d) and d[i + 2] == 0x00 and (i // 0x8000) in CODE_BANKS:
        nn = d[i + 1]
        # descartar falsos positivos: el byte anterior debe poder ser instruccion
        cnt[nn] += 1
        hits[nn].append(i)
    i += 1

print("LECTURAS LDA $00nn,X (BD nn 00) por offset del registro:")
for k, n in sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0])):
    print(f"  $00{k:02X}: {n} hits")
print(f"TOTAL: {sum(cnt.values())}")

# contexto de los offsets interesantes (los que varian entre personajes)
INTERES = [0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07,
           0x10, 0x11, 0x12, 0x13, 0x14, 0x15, 0x16, 0x17,
           0x18, 0x19, 0x1A, 0x1B, 0x1C, 0x1D, 0x1E, 0x1F,
           0x20, 0x21, 0x22, 0x23, 0x24, 0x25, 0x26]
for nn in INTERES:
    if nn not in hits:
        continue
    print()
    print("=" * 90)
    print(f"CONTEXTO de LDA $00{nn:02X},X  ({len(hits[nn])} hits)")
    print("=" * 90)
    for off in hits[nn][:6]:
        a = r.offset_to_addr(off)
        print(f"  --- ${a:06X} ---")
        for x in disasm_range(d, r.to_offset, r.offset_to_addr, off - 12, 0x30):
            o2 = r.to_offset(x.addr)
            mark = '>>' if x.addr == a else '  '
            print(f"  {mark} {x.addr:06X}  {d[o2:o2+x.size].hex(' '):<14}  {x.text}")
