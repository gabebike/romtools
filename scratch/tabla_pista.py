# -*- coding: utf-8 -*-
"""Lee las tablas $02:C3A2 (handlers) y $02:C1E3 (datos por $012E)."""
from __future__ import annotations
import sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snes import SNESRom

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")

print("=== despacho $02:C3A2: 10 punteros ===")
for i in range(10):
    p = r.u16(0x02C3A2 + 2 * i)
    print(f"  idx {i} ($012E={2*i:2d}) -> ${p:04X}")

print()
print("=== tabla $02:C1E3: 10 registros de 3 bytes (ptr, bank) ===")
for i in range(10):
    base = 0x02C1E3 + 3 * i
    ptr = r.u16(base)
    bank = r.u8(base + 2)
    print(f"  idx {i} ($012E={2*i:2d}) -> ${bank:02X}:{ptr:04X}   bytes={r.peek(base, 3).hex(' ')}")

print()
print("=== bytes crudos $02:C1D0..$02:C220 ===")
base = 0x02C1D0
for off in range(0, 0x50, 16):
    chunk = r.peek(base + off, 16)
    print(f"  ${base+off:06X}: {chunk.hex(' ')}")