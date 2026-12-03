"""vivos_102f39.py - Escritores de $102F,Y (99 2F 10) y $102B,Y para saber
si las ventanas $D0/$D8/$11C/$128 se evaluan sobre un valor vivo.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom          # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
out = Path(r"C:\Users\gab3\AppData\Local\Temp\vivos_102f39.txt")

with out.open("w", encoding="utf-8") as f:
    for pat, nom in ((b"\x99\x2f\x10", "STA $102F,Y"),
                     (b"\x8d\x2f\x10", "STA $102F"),
                     (b"\x99\x2b\x10", "STA $102B,Y")):
        i = 0
        hits = []
        while True:
            i = d.find(pat, i)
            if i < 0:
                break
            hits.append("$%06X" % r.offset_to_addr(i))
            i += 1
        f.write("%-14s %d: %s\n" % (nom, len(hits), " ".join(hits[:30])))
    f.write("\n=== lectores LDA $102F,Y (b9 2f 10) ===\n")
    i = 0
    hits = []
    while True:
        i = d.find(b"\xb9\x2f\x10", i)
        if i < 0:
            break
        hits.append("$%06X" % r.offset_to_addr(i))
        i += 1
    f.write("%d: %s\n" % (len(hits), " ".join(hits[:40])))

print("OK ->", out)
