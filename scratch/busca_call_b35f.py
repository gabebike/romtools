"""Busca llamadas a $B35F y alrededor para saber que indice llega en A."""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

d = Path(r"R:\win\Smash Tennis (Europe).sfc").read_bytes()


def addr_de_off(off):
    banco = off >> 15
    return 0x8000 + (off & 0x7FFF) + (banco << 16)


for pat, etiqueta in ((bytes.fromhex('20 5f b3'), 'JSR $B35F'),
                      (bytes.fromhex('5f b3'), '$B35F raw')):
    print(f"== {etiqueta}")
    i = 0
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        print(f"  {i:06X} ${addr_de_off(i):06X}  {d[max(0, i - 24):i + 12].hex(' ')}")
        i += 1
    print()
