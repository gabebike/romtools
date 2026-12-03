"""lee_00.py - Desensambla los lectores de P+$00 (LDA $7E0000,X) y
la zona $01AE90..$01AEC0 (lector de P+$27) para confirmar el grupo.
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

# --- 1) localizar AF 00 00 7E  (LDA $7E0000,X) ---
print("=" * 100)
print("LECTORES DE P+$00  (LDA $7E0000,X = AF 00 00 7E)")
print("=" * 100)
hits = []
for i in range(len(d) - 4):
    if d[i] == 0xAF and d[i + 1] == 0x00 and d[i + 2] == 0x00 and d[i + 3] == 0x7E:
        hits.append(i)
for h in hits:
    a = r.offset_to_addr(h)
    print(f"\n--- LDA $7E0000,X en ${a:06X} ---")
    start = h - 0x40
    for x in disasm_range(d, r.to_offset, r.offset_to_addr, start, 0xC0):
        o2 = r.to_offset(x.addr)
        mark = "  <<<" if x.addr == a else ""
        print(f"  {x.addr:06X}  {d[o2:o2 + x.size].hex(' '):<16}  {x.text}{mark}")

# --- 2) zona del lector de P+$27 ---
print()
print("=" * 100)
print("ZONA $01AE80 .. $01AEC8  (lector $7E0027,X)")
print("=" * 100)
for x in disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(0x01AE80), 0x48):
    o2 = r.to_offset(x.addr)
    mark = "  <<<" if x.addr == 0x01AEA5 else ""
    print(f"  {x.addr:06X}  {d[o2:o2 + x.size].hex(' '):<16}  {x.text}{mark}")

# --- 3) donde se carga X antes: mirar 0x30 bytes antes de AE90 ---
print()
print("=" * 100)
print("CADENA DE CARGA DE X  ($01AE60 .. $01AE90)")
print("=" * 100)
for x in disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(0x01AE60), 0x30):
    o2 = r.to_offset(x.addr)
    print(f"  {x.addr:06X}  {d[o2:o2 + x.size].hex(' '):<16}  {x.text}")
