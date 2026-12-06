"""Vuelca la region $85E0..$86C0 del bank 01 y busca escritores de $1074..$1082."""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snes import SNESRom          # noqa: E402
from disasm import disasm_range   # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

print("=" * 88)
print("REGION $01:85E0..$86C0 (offset 0x0085E0)")
print("=" * 88)
o0 = r.to_offset(0x8185E0)
for base in range(0x85E0, 0x86C0, 16):
    o = r.to_offset(0x810000 | base)
    fila = d[o:o + 16]
    hexa = ' '.join(f"{b:02X}" for b in fila)
    txt = ''.join(chr(b) if 32 <= b < 127 else '.' for b in fila)
    print(f"  ${base:04X}  {hexa}  {txt}")

print()
print("=" * 88)
print("ESCRITORES DE $1074...$1082 / LECTURAS RELEVANTES")
print("=" * 88)
for reg in (0x1074, 0x1078, 0x107C, 0x107E, 0x1080, 0x1088, 0x1084):
    for op, nombre in ((0x99, f"STA ${reg:04X},Y"), (0x9D, f"STA ${reg:04X},X"),
                       (0x8D, f"STA ${reg:04X}"), (0xB9, f"LDA ${reg:04X},Y")):
        pat = bytes([op, reg & 0xFF, reg >> 8])
        i = 0
        hits = []
        while True:
            j = d.find(pat, i)
            if j < 0:
                break
            hits.append(j)
            i = j + 1
        if hits:
            print(f"  {nombre}: {len(hits)} en " +
                  ", ".join(f"${r.offset_to_addr(j) >> 16:02X}:{r.offset_to_addr(j) & 0xFFFF:04X}"
                            for j in hits[:14]))
