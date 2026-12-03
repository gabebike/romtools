"""b7f6.py - Desensambla $01:B7F6..$01:B960 (colision cuerpo-pelota) para
verificar contra la ROM la regla _revisar_colision_cuerpo() de match.{py,gd}.

Comprueba:
  * los dos gates de altura ($1433 >= 8 px / <= 27 px que justifican
    GOLPE_ALTURA_MIN=0.45 y GOLPE_ALTURA_MAX=1.65)
  * si hay gate de distancia lateral / frontal (RADIO_CUERPO=0.34)
  * que el camino cierra el punto (JSL/JMP a $B7xx o STA de marcador)
  * si mira $10B8 / $102F / $1433 u otra variable de estado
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
out = Path(r"C:\Users\gab3\AppData\Local\Temp\b7f6.txt")

with out.open("w", encoding="utf-8") as f:
    f.write("=== $01:B7F0..$01:B960 (colision cuerpo-pelota) ===\n\n")
    for i in disasm_range(d, r.to_offset, r.offset_to_addr,
                          r.to_offset(0x01B7F0), 400, m=1, x=1):
        o = r.to_offset(i.addr)
        bb = d[o:o + i.size]
        f.write("  %06X  %-14s  %s\n" % (i.addr, bb.hex(" "), i.text))
        if i.addr > 0x01B958:
            break

    # ¿que JSR/JSL/JMP salen de ese tramo?
    f.write("\n=== llamadas salientes de $01B7F0..$01B960 ===\n")
    ini, fin = r.to_offset(0x01B7F0), r.to_offset(0x01B960)
    seg = d[ini:fin]
    for j in range(len(seg) - 3):
        b0 = seg[j]
        addr = 0x01B7F0 + j
        if b0 in (0x20, 0x22, 0x4C, 0x82, 0x5C, 0xDC, 0xFC):
            tgt = seg[j + 1] | (seg[j + 2] << 8)
            nom = {0x20: "JSR", 0x22: "JSL", 0x4C: "JMP",
                   0x82: "BRL", 0x5C: "JML", 0xDC: "JSL [abs]",
                   0xFC: "JSR (abs,X)"}[b0]
            f.write("  $%06X %s $%04X\n" % (addr, nom, tgt))

print("OK ->", out)
