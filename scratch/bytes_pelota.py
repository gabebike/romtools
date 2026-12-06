"""Bytes crudos $1420..$143F en frames de impacto."""
from __future__ import annotations

import struct
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

T2 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs2\traza2.bin")
REC = 1093
d = T2.read_bytes()

for fr in (3611, 3612, 3987, 3988, 3127, 3128, 2684, 2685):
    i = fr - 2149  # primera fila = frame 2149? comprobamos
    o = i * REC
    real = struct.unpack_from("<I", d, o)[0]
    if real != fr:
        # buscar
        for k in range(len(d) // REC):
            if struct.unpack_from("<I", d, k * REC)[0] == fr:
                o = k * REC
                break
    w = o + 4
    print(f"frame {fr}:")
    for base in range(0x1420, 0x1440, 16):
        raw = d[w + base - 0x1000: w + base - 0x1000 + 16]
        print(f"  ${base:04X}: " + ' '.join(f'{b:02X}' for b in raw))
    x16 = d[w + 0x42A - 0x1000] | (d[w + 0x42B - 0x1000] << 8)
    xb = d[w + 0x42B - 0x1000] | (d[w + 0x42C - 0x1000] << 8)
    print(f"  u16@$142A={x16} ({x16 / 256:.2f} px)   u16@$142B={xb}")
    print()
