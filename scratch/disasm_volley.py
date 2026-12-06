"""Desensambla los handlers volley $B0A9-$B0DC y vuelca $01:8600-$86B0."""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snes import SNESRom          # noqa: E402
from disasm import disasm_range   # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data


def disasm(addr, n, titulo):
    print()
    print("=" * 80)
    print(f"{titulo} (${addr >> 16:02X}:{addr & 0xFFFF:04X})")
    print("=" * 80)
    ins = disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(addr), n)
    for i in ins:
        o = r.to_offset(i.addr)
        print(f"  {i.addr:06X}  {d[o:o + i.size].hex(' '):<12}  {i.text}")


disasm(0x81B0A9, 20, "handlers volley")
print()
print("== $01:8600-$01:86B0 ==")
o = r.to_offset(0x018600)
for fila in range(0, 0xB0, 16):
    trozo = d[o + fila:o + fila + 16]
    print(f"  {0x018600 + fila:06X}  " + " ".join(f"{b:02X}" for b in trozo))
