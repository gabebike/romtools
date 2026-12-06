"""Busca llamadas a $808B65 / $808C70 / $808CDF y muestra el contexto."""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snes import SNESRom          # noqa: E402
from disasm import disasm_range   # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data


def buscar(target):
    pat = bytes([0x22, target & 0xFF, target >> 8, 0x80])
    hits = []
    i = 0
    while True:
        j = d.find(pat, i)
        if j < 0:
            break
        hits.append(j)
        i = j + 1
    return hits


for target, nom in ((0x8B65, '$808B65'), (0x8C70, '$808C70'),
                    (0x8CDF, '$808CDF'), (0x8B49, '$808B49')):
    hits = buscar(target)
    print("=" * 88)
    print(f"{nom}: {len(hits)} llamadas")
    print("=" * 88)
    for j in hits[:12]:
        a = r.offset_to_addr(j)
        ins = disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(a - 12), 14)
        print(f"--- ${a >> 16:02X}:{a & 0xFFFF:04X} ---")
        for k in ins:
            o = r.to_offset(k.addr)
            marca = " <<<" if k.addr == a else ""
            print(f"  {k.addr:06X}  {d[o:o + k.size].hex(' '):<12}  {k.text}{marca}")
        print()
