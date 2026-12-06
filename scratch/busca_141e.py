"""Busca en toda la ROM las escrituras a $141E (velocidad x de la pelota) y
$1422, y desensambla alrededor para ver el calculo de la componente lateral."""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snes import SNESRom          # noqa: E402
from disasm import disasm_range   # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

PATRONES = {
    "STA $141E (8D 1E 14)": bytes.fromhex("8d1e14"),
    "STA $141E,X (9D 1E 14)": bytes.fromhex("9d1e14"),
    "STZ $141E (9C 1E 14)": bytes.fromhex("9c1e14"),
    "STA $1422 (8D 22 14)": bytes.fromhex("8d2214"),
    "STA $1426 (8D 26 14)": bytes.fromhex("8d2614"),
}

for nombre, pat in PATRONES.items():
    print()
    print("=" * 88)
    print(nombre)
    print("=" * 88)
    i = 0
    hallados = 0
    while True:
        j = d.find(pat, i)
        if j < 0:
            break
        hallados += 1
        addr = r.offset_to_addr(j)
        print(f"  offset {j:06X}  addr ${addr >> 16:02X}:{addr & 0xFFFF:04X}")
        i = j + 1
    print(f"  total: {hallados}")

print()
print("=" * 88)
print("CONTEXTO DE LAS ESCRITURAS A $141E")
print("=" * 88)
for pat in (bytes.fromhex("8d1e14"), bytes.fromhex("9d1e14")):
    i = 0
    while True:
        j = d.find(pat, i)
        if j < 0:
            break
        i = j + 1
        addr = r.offset_to_addr(j)
        ini = max(0, j - 48)
        print()
        print(f"--- escritura en ${addr >> 16:02X}:{addr & 0xFFFF:04X} (offset {j:06X}) ---")
        ins = disasm_range(d, r.to_offset, r.offset_to_addr, ini, 80)
        for k in ins:
            o = r.to_offset(k.addr)
            marca = " <== " if k.addr <= addr < k.addr + k.size else "     "
            print(f"  {k.addr:06X}  {d[o:o+k.size].hex(' '):<10}{marca}{k.text}")
