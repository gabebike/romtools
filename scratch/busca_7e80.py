"""Busca escrituras/copias hacia $7E:80xx y el origen de $1074."""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snes import SNESRom          # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

print("=" * 88)
print("BUSQUEDA DE INMEDIATOS $80xx / $86xx EN EL CODIGO")
print("=" * 88)
for lo in (0x8000, 0x806B, 0x8082, 0x8080, 0x8601):
    # LDA #$xxxx = A9 lo hi
    pat = bytes([0xA9, lo & 0xFF, lo >> 8])
    hits = []
    i = 0
    while True:
        j = d.find(pat, i)
        if j < 0:
            break
        hits.append(j)
        i = j + 1
    print(f"  LDA #${lo:04X}: {len(hits)}")
    for j in hits[:20]:
        a = r.offset_to_addr(j)
        print(f"    ${a >> 16:02X}:{a & 0xFFFF:04X}")

print()
print("=" * 88)
print("BUSQUEDA DE STA/LDA ABSOLUTOS A $1074")
print("=" * 88)
for op, nom in ((0x8D, 'STA'), (0xAD, 'LDA'), (0x9D, 'STA abs,X'), (0xBD, 'LDA abs,X')):
    pat = bytes([op, 0x74, 0x10])
    hits = []
    i = 0
    while True:
        j = d.find(pat, i)
        if j < 0:
            break
        hits.append(j)
        i = j + 1
    print(f"  {nom} $1074: {len(hits)}")
    for j in hits[:20]:
        a = r.offset_to_addr(j)
        print(f"    ${a >> 16:02X}:{a & 0xFFFF:04X}")

print()
print("=" * 88)
print("PRIMEROS $80 BYTES DE LA ROM EN $01:8601 (referencia)")
print("=" * 88)
o = r.to_offset(0x818601)
print(' '.join(f"{b:02X}" for b in d[o:o + 32]))
