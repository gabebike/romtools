"""busca_tabla_86xx.py - Existe en la ROM una tabla de punteros $86xx de
24 entradas (la que usa HALLAZGOS 26.5 como mapeo indice->slot)?
Busca las secuencias consecutivas de palabras.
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

# secuencias de 4 y 6 palabras consecutivas del mapeo documentado
SEQS = {
    "8601 8605 8609 860D": [0x8601, 0x8605, 0x8609, 0x860D],
    "8611 8615 8621 8625": [0x8611, 0x8615, 0x8621, 0x8625],
    "8631 8635 8639 863D": [0x8631, 0x8635, 0x8639, 0x863D],
    "8641 8645 8649 8655": [0x8641, 0x8645, 0x8649, 0x8655],
    "8659 865D 8661 8679": [0x8659, 0x865D, 0x8661, 0x8679],
    "8685 868D 86A5 86AD": [0x8685, 0x868D, 0x86A5, 0x86AD],
    "8661 8671 8681 8691": [0x8661, 0x8671, 0x8681, 0x8691],
    "8681 8691 86A1": [0x8681, 0x8691, 0x86A1],
}

for nom, vals in SEQS.items():
    pat = b"".join(bytes([v & 0xFF, (v >> 8) & 0xFF]) for v in vals)
    hits = []
    i = 0
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        hits.append(i)
        i += 1
    print(f"{nom}: {len(hits)}")
    for h in hits[:6]:
        a = r.offset_to_addr(h)
        print(f"    ${a:06X} (banco {h // 0x8000:02X})")

# tambien: busca TODAS las palabras $86xx en bank 01 (mapa de consumidores)
print()
print("=" * 84)
print("PALABRAS $86xx EN BANCO 01 (fuera de la propia tabla $8601..$86B0)")
print("=" * 84)
for i in range(0x8000, 0x10000 - 1):
    w = d[i] | (d[i + 1] << 8)
    if 0x8601 <= w <= 0x86B0:
        a = r.offset_to_addr(i)
        if not (0x018601 <= a <= 0x0186B0):
            print(f"  ${a:06X}: ${w:04X}")
