"""busca_vram.py - Busca quien sube la fuente a VRAM: escrituras a $2116
(VRAMADDR) con immediatos y su contexto, para localizar el origen en ROM
de la fuente de tiles.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom          # noqa: E402
from disasm import disasm_range   # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

pats = [
    (b"\x8d\x16\x21", "STA $2116 (VRAMADDR lo)"),
    (b"\x8d\x17\x21", "STA $2117 (VRAMADDR hi)"),
    (b"\x8d\x18\x21", "STA $2118 (VMDATA lo)"),
    (b"\x8d\x02\x43", "STA $4302 (DMA A1T lo)"),
    (b"\x8d\x05\x43", "STA $4305 (DMA A1B0/A1T?)"),
]
for pat, nm in pats:
    print("=" * 90)
    print(nm)
    print("=" * 90)
    i = 0
    n = 0
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        a = r.offset_to_addr(i)
        if (a >> 16) in (0x00, 0x01, 0x02, 0x03):
            n += 1
            # contexto: 16 bytes antes
            ini = max(0, i - 16)
            print("  $%06X  prev: %s" % (a, d[ini:i].hex(" ")))
        i += 1
    print("  total en bancos 00-03: %d" % n)
