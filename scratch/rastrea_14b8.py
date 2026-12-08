"""Rastrea $14B8: quien lo escribe y que significa. Tambien $1070/$1470/$0148.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snes import SNESRom          # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data


def addr_de_off(off):
    banco = off >> 15
    return 0x8000 + (off & 0x7FFF) + (banco << 16)


for objetivo in ('b8 14', '70 14', '70 10', '48 01', '4e 01', '74 01', '02 14'):
    print(f"== {objetivo}")
    i = 0
    n = 0
    while n < 60:
        i = d.find(bytes.fromhex(objetivo), i)
        if i < 0:
            break
        # solo si el byte anterior sugiere store (8d/9d/99/9f/8f/9c/9e/85/86/64)
        print(f"   {i:06X} ${addr_de_off(i):06X}  ctx={d[max(0, i - 6):i + 8].hex(' ')}")
        i += 1
        n += 1
    print()
