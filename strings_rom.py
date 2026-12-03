"""strings_rom.py - Vuelca cadenas ASCII imprimibles de la ROM (>=4) con direccion.
Sirve para localizar la tabla de nombres de los personajes.
"""
from __future__ import annotations

import sys
import re
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom  # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

pat = re.compile(rb"[\x20-\x7E]{4,}")
for m in pat.finditer(d):
    off = m.start()
    addr = r.offset_to_addr(off)
    txt = m.group().decode('ascii')
    # solo mostramos bancos 00-03 y 06-0F (texto/UI)
    if off // 0x8000 in (0x00, 0x01, 0x02, 0x03, 0x06, 0x07, 0x08, 0x09,
                         0x0A, 0x0B, 0x0C, 0x0D, 0x0E, 0x0F):
        print(f"${addr:06X}  {txt!r}")
