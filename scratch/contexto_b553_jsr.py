"""Busca JSR $B553 / JSR $B35F en banco 81 y contexto amplio."""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snes import SNESRom          # noqa: E402
from disasm import disasm_range   # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

# rango de banco 81
lo = r.to_offset(0x818000)
hi = r.to_offset(0x81FFFF)
seg = d[lo:hi]


def buscar(pat):
    hits = []
    i = 0
    while True:
        j = seg.find(pat, i)
        if j < 0:
            break
        hits.append(lo + j)
        i = j + 1
    return hits


for pat, nom in ((bytes([0x20, 0x53, 0xB5]), 'JSR $B553'),
                 (bytes([0x20, 0x5F, 0xB3]), 'JSR $B35F'),
                 (bytes([0x4C, 0x53, 0xB5]), 'JMP $B553')):
    hits = buscar(pat)
    print("=" * 88)
    print(f"{nom}: {len(hits)}")
    print("=" * 88)
    for j in hits[:10]:
        a = r.offset_to_addr(j)
        ins = disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(a - 24), 26)
        print(f"--- ${a >> 16:02X}:{a & 0xFFFF:04X} ---")
        for k in ins:
            o = r.to_offset(k.addr)
            marca = " <<<" if k.addr == a else ""
            print(f"  {k.addr:06X}  {d[o:o + k.size].hex(' '):<12}  {k.text}{marca}")
        print()
