"""Busca llamadas a $81B553 y muestra contexto; tambien $808CDF y $B35F."""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snes import SNESRom          # noqa: E402
from disasm import disasm_range   # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data


def buscar(target, bank):
    pat = bytes([0x22, target & 0xFF, target >> 8, bank])
    hits = []
    i = 0
    while True:
        j = d.find(pat, i)
        if j < 0:
            break
        hits.append(j)
        i = j + 1
    return hits


for target, bank, nom in ((0xB553, 0x81, '$B553'),
                          (0x8CDF, 0x80, '$808CDF'),
                          (0xB35F, 0x81, '$B35F')):
    hits = buscar(target, bank)
    print("=" * 88)
    print(f"{nom}: {len(hits)} llamadas")
    print("=" * 88)
    for j in hits[:16]:
        a = r.offset_to_addr(j)
        ins = disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(a - 20), 22)
        print(f"--- ${a >> 16:02X}:{a & 0xFFFF:04X} ---")
        for k in ins:
            o = r.to_offset(k.addr)
            marca = " <<<" if k.addr == a else ""
            print(f"  {k.addr:06X}  {d[o:o + k.size].hex(' '):<12}  {k.text}{marca}")
        print()
