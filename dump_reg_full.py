"""dump_reg_full.py - Vuelca el registro completo ($00..$36) de las 26 V
con columna ASCII para localizar un campo de nombre legible.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom  # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
base = r.to_offset(0x018000)

def asc(b: bytes) -> str:
    return ''.join(chr(c) if 32 <= c < 127 else '.' for c in b)

for v in range(26):
    p = d[base + 2 * v] | (d[base + 2 * v + 1] << 8)
    off = r.to_offset(0x010000 + p)
    b = d[off:off + 0x37]
    print(f"V{v:<3} ${p:04X}")
    for row in range(0, 0x37, 16):
        chunk = b[row:row + 16]
        print(f"   +${row:02X}  {chunk.hex(' '):<47}  {asc(chunk)}")
    print()
