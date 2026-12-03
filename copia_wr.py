"""copia_wr.py - Busca el bucle que copia ROM $01:8000..$86xx a la
imagen WRAM $7E8000.. (necesaria porque $01B35F lee SIEMPRE
LDA $7E0000,X con X = resultado del resolutor, tambien para $86xx).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom          # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

PATS = [
    (b"\x99\x00\x80", "STA $8000,Y"),
    (b"\x9d\x00\x80", "STA $8000,X"),
    (b"\x99\x01\x86", "STA $8601,Y"),
    (b"\x9d\x01\x86", "STA $8601,X"),
    (b"\x8d\x01\x86", "STA $8601"),
    (b"\x8f\x01\x86\x7e", "STA $7E8601 long"),
    (b"\x8f\x00\x80\x7e", "STA $7E8000 long"),
    (b"\x8d\x81\x21", "STA $2181 (puerto WRAM)"),
    (b"\x8d\x82\x21", "STA $2182"),
    (b"\xaf\x00\x80\x01", "LDA $018000 long"),
]
for pat, nom in PATS:
    hits = []
    i = 0
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        hits.append(r.offset_to_addr(i))
        i += 1
    print("%-24s %2d  %s" % (nom, len(hits),
                             ["$%06X" % h for h in hits[:8]]))
