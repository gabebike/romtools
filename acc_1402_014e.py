"""acc_1402_014e.py - Desensambla los contextos de $1402 (estado) y $014E
(contador) en la ROM para traducir los dos gates de $01B7F6 que faltan en
_revisar_colision_cuerpo:  LDA $014E / BNE  y  LDA $1402 / CMP #$0008.

Rangos a volcar:
  $018BE0..$018C70   STA $1402 = 8  (punto/saque?)
  $0190D0..$019215   LDX/STX $1402 (maquina de estados indexada)
  $019500..$0196C0   DEC $014E + LDA $014E  (contador)
  $0197E0..$019980   LDA $014E (lecturas)
  $01A4A0..$01A545   LDA $1402 / STA $1402 = 4 (punto?)
  $01B640..$01B680   LDA $014E cerca de la rutina de colision
  $01BC90..$01BCE0   LDA $1402 + LDA $014E (¿segunda rutina?)
  $01C150..$01C175   LDA $014E
  $02E450..$02E4A0   STA $014E (unico STA)
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom  # noqa: E402
from disasm import disasm_range  # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
out = Path(r"C:\Users\gab3\AppData\Local\Temp\ctx_1402_014e.txt")

RANGOS = [
    (0x018BE0, 0x018C70, "STA $1402=8"),
    (0x0190D0, 0x019215, "LDX/STX $1402"),
    (0x019500, 0x0196C0, "DEC $014E"),
    (0x0197E0, 0x019980, "LDA $014E (2)"),
    (0x01A4A0, 0x01A545, "LDA/STA $1402=4"),
    (0x01B640, 0x01B680, "LDA $014E cerca colision"),
    (0x01BC90, 0x01BCE0, "LDA $1402+$014E (2a rutina)"),
    (0x01C150, 0x01C175, "LDA $014E (3)"),
    (0x02E450, 0x02E4A0, "STA $014E"),
]

with out.open("w", encoding="utf-8") as f:
    for a, b, titulo in RANGOS:
        f.write("\n=== $%06X..$%06X  (%s) ===\n" % (a, b, titulo))
        for i in disasm_range(d, r.to_offset, r.offset_to_addr,
                              r.to_offset(a), (b - a) * 2, m=1, x=1):
            if i.addr >= b:
                break
            o = r.to_offset(i.addr)
            bb = d[o:o + i.size]
            marca = ""
            txt = i.text
            if "$014E" in txt or "$1402" in txt:
                marca = " <<"
            f.write("  %06X  %-14s  %s%s\n" % (i.addr, bb.hex(" "), txt, marca))

print("OK ->", out)
