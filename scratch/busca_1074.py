"""Busca escritores/lectores de $1074 y $10B8 en la ROM."""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snes import SNESRom  # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

# STA $1074,Y = 99 74 10 ; STA $1074,X = 9D 74 10 ; STA $1074 = 8D 74 10
# LDA $1074,Y = B9 74 10 ; LDX $1074,Y = BE 74 10
patrones = {
    "STA 1074,Y": bytes([0x99, 0x74, 0x10]),
    "STA 1074,X": bytes([0x9D, 0x74, 0x10]),
    "STA 1074": bytes([0x8D, 0x74, 0x10]),
    "LDA 1074,Y": bytes([0xB9, 0x74, 0x10]),
    "LDX 1074,Y": bytes([0xBE, 0x74, 0x10]),
    "STA 10B8,Y": bytes([0x99, 0xB8, 0x10]),
    "STA 10B8,X": bytes([0x9D, 0xB8, 0x10]),
    "STA 10B8": bytes([0x8D, 0xB8, 0x10]),
    "LDA 10B8,Y": bytes([0xB9, 0xB8, 0x10]),
    "LDX 10B8,Y": bytes([0xBE, 0xB8, 0x10]),
}

for nombre, pat in patrones.items():
    print(f"--- {nombre} ---")
    i = 0
    while True:
        j = d.find(pat, i)
        if j < 0:
            break
        print(f"  {r.offset_to_addr(j):06X}")
        i = j + 1
