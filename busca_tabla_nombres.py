"""busca_tabla_nombres.py - Busca una tabla de nombres de personajes con
la firma (glifo >= $80, attr in {0x15,0x16,0x20}) en pares, rachas largas.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom          # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

ATTRS = {0x15, 0x16, 0x20, 0x00}

print("=== rachas de pares (glifo>=0x80, attr valida) de >= 6 bytes ===")
i = 0
rachas = []
while i < len(d) - 1:
    if d[i] >= 0x80 and d[i + 1] in ATTRS:
        j = i
        while j < len(d) - 1 and d[j] >= 0x80 and d[j + 1] in ATTRS:
            j += 2
        if j - i >= 6:
            rachas.append((i, j))
        i = j + 2 if j > i else i + 1
    else:
        i += 1

for a, b in rachas:
    addr = r.offset_to_addr(a)
    if (addr >> 16) not in (0x00, 0x01, 0x02, 0x03, 0x08, 0x09, 0x0A):
        continue
    glifos = [d[k] for k in range(a, b, 2)]
    attrs = [d[k] for k in range(a + 1, b, 2)]
    print("  $%06X  len=%2d glifos=%s attrs=%s"
          % (addr, len(glifos), " ".join("%02X" % g for g in glifos),
             " ".join("%02X" % x for x in attrs)))

print()
print("=== ocurrencias de los primeros 6 bytes de cada registro fuera de $8000-$8600 ===")
# primeros 3 bytes crudos (glifo, attr, glifo) de cada registro
RAW = {}
for v in range(20):
    P = 0x806B + v * 0x37
    off = 0x8000 + (P & 0x7FFF)
    RAW[v] = d[off:off + 8]

for v in range(20):
    gl = RAW[v]
    pat = bytes(gl[:3])
    hits = []
    i = 0
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        a = r.offset_to_addr(i)
        if not (0x8000 <= (a & 0xFFFF) < 0x8600 and (a >> 16) == 1):
            hits.append("$%06X" % a)
        i += 1
    if hits:
        print("  V%02d %-24s -> %s" % (v, " ".join("%02X" % g for g in gl), hits[:6]))
