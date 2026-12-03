"""nmi_07f0.py - Vector NMI ($00:FFEA) + lectura de $0090 y $07F0 en el
handler. Para §39 (destino VRAM $6821 de la rutina nombre $018D4A).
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

# vectores LoROM: file = 0x7FEA (NMI), 0x7FEE (IRQ), 0x7FFC (RESET)
for nom, off in (("NMI", 0x7FEA), ("RESET", 0x7FFC), ("IRQ", 0x7FEE)):
    v = d[off] | (d[off + 1] << 8)
    print("%s vector = $%04X (banco 00)" % (nom, v))

nmi = d[0x7FEA] | (d[0x7FEB] << 8)
print()
print("=== NMI $%04X (banco 00) ===" % nmi)
for i in disasm_range(d, r.to_offset, r.offset_to_addr,
                      r.offset_to_addr(nmi), 90, m=1, x=1):
    o = r.to_offset(i.addr)
    b = d[o:o + i.size]
    print("  %06X  %-12s  %s" % (i.addr, b.hex(" "), i.text))
    if i.addr >= nmi + 0x80:
        break
