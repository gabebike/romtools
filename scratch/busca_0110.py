"""Busca escritores/lectores de $0110, $1070 y $0110,X."""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snes import SNESRom  # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

patrones = {
    "STA 0110": bytes([0x8D, 0x10, 0x01]),
    "STA 0110,X": bytes([0x9D, 0x10, 0x01]),
    "STA 0110,Y": bytes([0x99, 0x10, 0x01]),
    "LDA 0110": bytes([0xAD, 0x10, 0x01]),
    "LDA 0110,X": bytes([0xBD, 0x10, 0x01]),
    "LDA 0110,Y": bytes([0xB9, 0x10, 0x01]),
    "LDX #0110": bytes([0xA2, 0x10, 0x01]),
    "STA 1070,Y": bytes([0x99, 0x70, 0x10]),
    "STA 1070,X": bytes([0x9D, 0x70, 0x10]),
    "STA 1070": bytes([0x8D, 0x70, 0x10]),
    "LDA 1070,Y": bytes([0xB9, 0x70, 0x10]),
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
