"""Busca en la ROM los bloques de 4 bytes observados en WRAM."""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snes import SNESRom  # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

# (spd, b1, g1, g2) observados en la sonda
bloques = [
    (42, 0x1F, 18, 20),   # 82EB char0 raw id 6
    (47, 0x1B, 18, 18),   # 820F char0 raw id 6
    (50, 0x19, 18, 20),   # 8207 char0 raw id 2
    (43, 0x14, 9, 31),    # 82E3 char0 raw id 2
    (61, 0x26, 52, 20),   # 8601
    (50, 0x06, 5, 21),    # 8649
    (41, 0x19, 24, 6),    # 81D8 char1 raw id 6
    (42, 0x2C, 40, 10),   # 81D0 char1 raw id 2
]

for spd, b1, g1, g2 in bloques:
    pat = bytes([spd, b1, g1, g2])
    hits = []
    i = 0
    while True:
        j = d.find(pat, i)
        if j < 0:
            break
        hits.append(r.offset_to_addr(j))
        i = j + 1
    print(f"{pat.hex(' ')}  ({spd},{b1},{g1},{g2})  -> " +
          (", ".join(f"{a:06X}" for a in hits[:12]) if hits else "NO ENCONTRADO"))
