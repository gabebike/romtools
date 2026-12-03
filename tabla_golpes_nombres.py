"""tabla_golpes_nombres.py - Vuelca la zona $018D00..$019400 (nombres de golpes)
y desensambla el renderer de texto en $009330..$009440 y el copiador $008D90..$008DE0.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom          # noqa: E402
from disasm import disasm_range   # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data


def dump(addr, n):
    off = r.to_offset(addr)
    print("=" * 96)
    print(f"VUELCO ${addr:06X} + {n} bytes")
    print("=" * 96)
    for i in range(0, n, 16):
        b = d[off + i: off + i + 16]
        txt = ''.join(chr(c) if 32 <= c < 127 else '.' for c in b)
        print(f"  ${addr + i:06X}  {b.hex(' '):<47}  {txt}")


def dis(addr, n):
    off = r.to_offset(addr)
    print("=" * 96)
    print(f"DESENSAMBLADO ${addr:06X} + {n}")
    print("=" * 96)
    for x in disasm_range(d, r.to_offset, r.offset_to_addr, off, n):
        o2 = r.to_offset(x.addr)
        print(f"  {x.addr:06X}  {d[o2:o2 + x.size].hex(' '):<16}  {x.text}")


dump(0x018D60, 0x6C0)
print()
dis(0x009330, 0x120)
print()
dis(0x008D90, 0x60)
