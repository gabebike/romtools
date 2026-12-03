"""tabla_34.py - Vuelca las 34 entradas del despacho $01:B061
(JMP ($B061,X) en $01B046) directamente de la ROM, para §39.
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


def w20(bank: int, addr: int) -> int:
    """Palabra little-endian en bank:addr."""
    off = r.to_offset((bank << 16) | addr)
    return d[off] | (d[off + 1] << 8)


print("JMP ($B061,X) en $01B046 -> bytes %02X %02X %02X"
      % tuple(d[r.to_offset(0x01B046):r.to_offset(0x01B046) + 3]))
print()
print(" n   tabla   destino")
for i in range(34):
    dest = w20(0x01, 0xB061 + 2 * i)
    print("%2d  $%04X  $%04X" % (i, 0xB061 + 2 * i, dest))

print()
print("=== primeras 5 instrucciones de cada destino ===")
for i in range(34):
    dest = w20(0x01, 0xB061 + 2 * i)
    ins = disasm_range(d, r.to_offset, r.offset_to_addr,
                       r.to_offset(0x010000 | dest), 5)
    txt = " ; ".join(x.text for x in ins)
    print("%2d $%04X  %s" % (i, dest, txt))
