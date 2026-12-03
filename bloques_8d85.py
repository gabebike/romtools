"""bloques_8d85.py - Vuelca los 24 bloques de 0x20 B completos que apunta
$01:8D85 (nombre + variante) con interpretacion ASCII y como par
(tile,attr), para §39.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom          # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data


def rd16(bank: int, addr: int) -> int:
    off = r.to_offset((bank << 16) | addr)
    return d[off] | (d[off + 1] << 8)


NOM = ["SENSYU A", "SENSYU B", "SENSYU C", "SENSYU D",
       "KYOUTUU A", "KYOUTUU B", "KYOUTUU C", "KYOUTUU D",
       "VOLLEY A", "VOLLEY B", "VOLLEY C", "VOLLEY D",
       "L-VOLLEY A", "L-VOLLEY B", "L-VOLLEY C", "L-VOLLEY D",
       "H-VOLLEY A", "H-VOLLEY B", "H-VOLLEY C", "H-VOLLEY D",
       "SMASH A", "SMASH B", "SERVICE A", "SERVICE B"]

for i in range(24):
    ptr = rd16(0x01, 0x8D85 + 2 * i)
    off = r.to_offset(0x010000 | ptr)
    blk = d[off:off + 0x20]
    # lineas: pares (tile,attr) -> 16 por linea? 0x20 = 32 B = 2 lineas de 16
    def linea(b):
        tiles = b[0::2]
        attrs = b[1::2]
        s = "".join(chr(t) if 0x20 <= t < 0x7F else "." for t in tiles)
        return tiles, attrs, s
    t1, a1, s1 = linea(blk[0:16])
    t2, a2, s2 = linea(blk[16:32])
    print("[%2d] $%04X  %-11s" % (i, ptr, NOM[i]))
    print("     L1 tiles=%s" % " ".join("%02X" % t for t in t1))
    print("         attrs=%s  ascii=%r" % (" ".join("%02X" % a for a in a1), s1))
    print("     L2 tiles=%s" % " ".join("%02X" % t for t in t2))
    print("         attrs=%s  ascii=%r" % (" ".join("%02X" % a for a in a2), s2))
