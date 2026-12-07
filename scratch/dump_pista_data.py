# -*- coding: utf-8 -*-
"""Dump de los datos que carga $02:C1E3 para cada handler."""
from __future__ import annotations
import sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snes import SNESRom

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
fuentes = {
    0: 0x9A90B9, 1: 0x9A938E, 2: 0x99F2F1, 3: 0x9A915C, 4: 0x9A8411,
    5: 0x9A8F64, 6: 0x9A8F64, 7: 0x9A8F64, 8: 0x9A8F64, 9: 0x9A8F64,
}
for i, addr in fuentes.items():
    datos = r.peek(addr, 96)
    print(f"=== idx {i} (${addr>>16:02X}:{addr&0xFFFF:04X}) ===")
    for off in range(0, 96, 16):
        print(f"  +{off:03X}: {datos[off:off+16].hex(' ')}")
    print()