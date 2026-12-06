"""Comprueba el mapeo banco $80 y los bytes reales de $808B65."""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROM = Path(r"R:\win\Smash Tennis (Europe).sfc")
d = ROM.read_bytes()
print("tam", len(d))

for off in (0x0B65, 0x8B65):
    chunk = d[off:off + 64]
    print(f"\noffset 0x{off:06X}:")
    print("  " + chunk[:48].hex(" "))


def line(off, n=60):
    print(f"\n== 0x{off:04X} ==")
    print(d[off:off + n].hex(" "))


line(0x0B65)
