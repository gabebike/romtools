"""Verifica donde esta de verdad la tabla de 24 golpes y el mapeo del ROM."""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snes import SNESRom  # noqa: E402

p = Path(r"R:\win\Smash Tennis (Europe).sfc")
d = p.read_bytes()
print("tamano:", hex(len(d)))
print("cabecera 512?:", len(d) % 0x8000)
print("primeros 16:", d[:16].hex(' '))

# entrada 0 documentada: Spd=61, Vz*16=38, G1=52, G2=20
pat = bytes([61, 38, 52, 20])
for base in (0x000000, 0x000200, 0x008000, 0x010000, 0x018000, 0x020000):
    i = d.find(pat, base, base + 0x8000)
    if i >= 0:
        print(f"patron entrada0 en base {base:06X}: {i:06X}")

for off in (0x000601, 0x008601, 0x010601, 0x018601, 0x020601):
    print(f"{off:06X}: {d[off:off+32].hex(' ')}")

r = SNESRom(str(p))
for a in (0x018601, 0x01B040, 0x81B040, 0x01C430):
    try:
        print(f"to_offset({a:06X}) = {r.to_offset(a):06X}")
    except Exception as e:
        print(f"to_offset({a:06X}) error: {e}")
