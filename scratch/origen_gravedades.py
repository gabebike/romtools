"""Encuentra el origen exacto de GRAVEDADES_ROM en $01:8600-$86B0."""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snes import SNESRom  # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
o0 = r.to_offset(0x018600)
region = d[o0:o0 + 0xC0]

CLON = [
    (52.0, 20.0), (25.0, 28.0), (25.0, 25.0), (27.0, 28.0),
    (21.0, 43.0), (64.0, 64.0), (45.0, 40.0), (56.0, 56.0),
    (22.0, 32.0), (3.0, 56.0), (2.0, 52.0), (1.0, 24.0),
    (25.0, 25.0), (22.0, 30.0), (5.0, 21.0), (5.0, 52.0),
    (14.0, 14.0), (14.0, 31.0), (20.0, 31.0), (17.0, 32.0),
    (34.0, 34.0), (54.0, 54.0), (61.0, 61.0), (75.0, 75.0),
]

print("idx  par      offset  registro (spd,b1,g1,g2)")
for i, (g1, g2) in enumerate(CLON):
    hallados = []
    for off in range(0, len(region) - 3):
        if region[off + 2] == g1 and region[off + 3] == g2:
            reg = region[off:off + 4]
            hallados.append((0x018600 + off, tuple(reg)))
    txt = "; ".join(f"${a:06X}=({b[0]},{b[1]},{b[2]},{b[3]})" for a, b in hallados[:6])
    print(f"{i:2d}  ({g1:2.0f},{g2:2.0f})  {txt if txt else 'NO'}")

print()
print("Ventanas cada 4 bytes desde $8601:")
for a in range(0x018601, 0x0186A0, 4):
    off = r.to_offset(a)
    b = d[off:off + 4]
    print(f"  ${a:06X}: ({b[0]:3d},{b[1]:3d},{b[2]:3d},{b[3]:3d})")
