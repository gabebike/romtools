"""cola_vram.py - Escrituras en los slots $07F0..$07FC (incluye indexados
STA $07F0,Y/$07F0,X) y escritores de la bandera $0090. Para §39.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom          # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data


def barrer(pat, nom, maxn=40):
    i = 0
    hits = []
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        hits.append(r.offset_to_addr(i))
        i += 1
    print("%-26s %3d  %s" % (nom, len(hits),
                             ["$%06X" % h for h in hits[:maxn]]))


print("=== escrituras en la cola VRAM ===")
barrer(b"\x99\xf0\x07", "STA $07F0,Y")
barrer(b"\x9d\xf0\x07", "STA $07F0,X")
barrer(b"\x8d\xf0\x07", "STA $07F0")
barrer(b"\x8e\xf0\x07", "STX $07F0")
barrer(b"\x8c\xf0\x07", "STY $07F0")
barrer(b"\x99\xf2\x07", "STA $07F2,Y")
barrer(b"\x99\xfc\x07", "STA $07FC,Y")

print()
print("=== bandera $0090 ===")
barrer(b"\x85\x90", "STA $90")
barrer(b"\x8d\x90\x00", "STA $0090")
barrer(b"\x05\x90", "ORA $90")
barrer(b"\x25\x90", "AND $90")
barrer(b"\xc5\x90", "CMP $90")
barrer(b"\xe5\x90", "SBC $90")
barrer(b"\x45\x90", "EOR $90")
barrer(b"\x65\x90", "ADC $90")
