"""disasm_fuente.py - Desensambla el render de texto/fuente de bank 00
($009200..$0094C0) para ver de donde sale la fuente de tiles.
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

ini = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0x009200
fin = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0x0094C0

for x in disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(ini), fin - ini):
    o = r.to_offset(x.addr)
    b = d[o:o + x.size]
    extra = ""
    if b[0] == 0xBD and b[2] == 0x00:
        extra = "  ; LDA $00%02X,X" % b[1]
    if b[0] == 0x9D and b[2] == 0x00:
        extra = "  ; STA $00%02X,X" % b[1]
    if b[0] == 0x20:
        extra = "  ; JSR $%04X" % (b[1] | (b[2] << 8))
    if b[0] == 0x4C:
        extra = "  ; JMP $%04X" % (b[1] | (b[2] << 8))
    if b[0] == 0xAD:
        extra = "  ; LDA $%04X" % (b[1] | (b[2] << 8))
    if b[0] == 0x8D:
        extra = "  ; STA $%04X" % (b[1] | (b[2] << 8))
    if b[0] == 0xA9:
        extra = "  ; #$%04X" % (b[1] | (b[2] << 8)) if len(b) >= 3 else ""
    print("  %06X  %-14s  %s%s" % (x.addr, b.hex(" "), x.text, extra))
