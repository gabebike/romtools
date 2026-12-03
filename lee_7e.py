"""lee_7e.py - Enumera TODAS las lecturas LDA $7E00xx,X (BF xx 00 7E) en bancos
de codigo, con contexto, para ver que offsets del registro se leen.
"""
from __future__ import annotations

import sys
from pathlib import Path
from collections import Counter

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom          # noqa: E402
from disasm import disasm_range   # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

CODE_BANKS = (0x00, 0x01, 0x02, 0x03, 0x06, 0x07, 0x08, 0x09, 0x0A, 0x0B,
              0x0C, 0x0D, 0x0E, 0x0F, 0x10, 0x11)

cnt = Counter()
hits = []
i = 0
while True:
    i = d.find(b"\xbf", i)
    if i < 0:
        break
    if i + 4 <= len(d) and d[i+2] == 0x00 and d[i+3] == 0x7E and (i // 0x8000) in CODE_BANKS:
        cnt[d[i+1]] += 1
        hits.append((i, d[i+1]))
    i += 1

print("Offsets leidos como LDA $7E00xx,X en bancos de codigo:")
for k, n in sorted(cnt.items()):
    print(f"  $7E00{k:02X}: {n} hits")
print(f"TOTAL: {sum(cnt.values())}")

# contexto de los no-$27
print()
for off, k in hits:
    if k == 0x27:
        continue
    a = r.offset_to_addr(off)
    ins = disasm_range(d, r.to_offset, r.offset_to_addr, off - 8, 9)
    print(f"  --- ${a:06X} (offset ${k:02X}) ---")
    for x in ins:
        o2 = r.to_offset(x.addr)
        mark = '>>' if x.addr == a else '  '
        print(f"  {mark} {x.addr:06X}  {d[o2:o2+x.size].hex(' '):<14}  {x.text}")
