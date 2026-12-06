"""Busca llamadas a $B040 y el codigo que prepara $10B8 antes del despacho."""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snes import SNESRom          # noqa: E402
from disasm import disasm_range   # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data


def buscar(op, target, nom):
    pat = bytes([op, target & 0xFF, target >> 8])
    hits = []
    i = 0
    while True:
        j = d.find(pat, i)
        if j < 0:
            break
        hits.append(j)
        i = j + 1
    print(f"{nom} ${target:04X}: {len(hits)}")
    for j in hits:
        a = r.offset_to_addr(j)
        print(f"  ${a >> 16:02X}:{a & 0xFFFF:04X}")
    return hits


print("=" * 88)
print("LLAMADAS")
print("=" * 88)
hb = buscar(0x20, 0xB040, "JSR")
hj = buscar(0x22, 0xB040, "JSL")

print()
print("=" * 88)
print("CONTEXTO DE CADA JSR/JSL (20 instrucciones antes)")
print("=" * 88)
for j in hb + hj:
    a = r.offset_to_addr(j)
    print(f"--- ${a >> 16:02X}:{a & 0xFFFF:04X} ---")
    ins = disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(a - 70), 22)
    for k in ins:
        o = r.to_offset(k.addr)
        marca = " <<<" if k.addr == a else ""
        print(f"  {k.addr:06X}  {d[o:o + k.size].hex(' '):<12}  {k.text}{marca}")
    print()

print("=" * 88)
print("TODAS LAS ESCRITURAS A $10B8 (B9 74 10 es lectura; 99 B8 10 es STA abs,Y)")
print("=" * 88)
for op, nom in ((0x99, "STA $10B8,Y"), (0x9D, "STA $10B8,X"), (0x8D, "STA $10B8")):
    pat = bytes([op, 0xB8, 0x10])
    i = 0
    while True:
        j = d.find(pat, i)
        if j < 0:
            break
        i = j + 1
        a = r.offset_to_addr(j)
        print(f"  {nom}: ${a >> 16:02X}:{a & 0xFFFF:04X}")
