"""verif_nom39.py - Verificación final para §39:
  A) tabla de punteros $018D85: 24? 30? palabras -> a que bloque apuntan
  B) bytes crudos $01ACF8..$01AD40 (escritura $01AD08) -> formula exacta
  C) bytes crudos $01AE20..$01AE40 (escritura $01AE39) -> formula exacta
  D) rango real de indices $10B8 que producen los 9 escritores (resumen)
Salida a $env:TEMP\\verif_nom39.txt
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
out = Path(r"C:\Users\gab3\AppData\Local\Temp\verif_nom39.txt")


def w(s=""):
    with out.open("a", encoding="utf-8") as f:
        f.write(s + "\n")


out.write_text("", encoding="utf-8")

# A) tabla de punteros
w("=== A) palabras en $018D85 (X = 0,2,4...) ===")
for x in range(0, 64, 2):
    o = r.to_offset(0x018D85 + x)
    v = d[o] | (d[o + 1] << 8)
    ok = 0x8DB5 <= v <= 0x90B5
    w("  X=%2d  addr $%04X  ptr $%04X %s" % (x, 0x8D85 + x, v,
                                              "<-- bloque" if ok else ""))
w()

# B) escritura $01AD08
w("=== B) $01ACF8..$01AD40 (bytes crudos + disasm) ===")
b = d[r.to_offset(0x01ACF8):r.to_offset(0x01AD40)]
for i in range(0, len(b), 16):
    w("  %04X: %s" % (0xACF8 + i, b[i:i + 16].hex(" ")))
w("--- disasm desde $01ACF8 (alineado a $01ACF8) ---")
for i in disasm_range(d, r.to_offset, r.offset_to_addr,
                      r.to_offset(0x01ACF8), 40, m=1, x=1):
    o = r.to_offset(i.addr)
    bb = d[o:o + i.size]
    w("  %06X  %-12s  %s" % (i.addr, bb.hex(" "), i.text))
    if i.addr >= 0x01AD40:
        break
w()

# C) escritura $01AE39
w("=== C) $01AE1C..$01AE40 ===")
b = d[r.to_offset(0x01AE1C):r.to_offset(0x01AE40)]
for i in range(0, len(b), 16):
    w("  %04X: %s" % (0xAE1C + i, b[i:i + 16].hex(" ")))
w("--- disasm desde $01AE1C ---")
for i in disasm_range(d, r.to_offset, r.offset_to_addr,
                      r.to_offset(0x01AE1C), 40, m=1, x=1):
    o = r.to_offset(i.addr)
    bb = d[o:o + i.size]
    w("  %06X  %-12s  %s" % (i.addr, bb.hex(" "), i.text))
    if i.addr >= 0x01AE40:
        break
w()

# D) escritura $01A597 (contexto)
w("=== D) $01A580..$01A5A0 ===")
for i in disasm_range(d, r.to_offset, r.offset_to_addr,
                      r.to_offset(0x01A580), 40, m=1, x=1):
    o = r.to_offset(i.addr)
    bb = d[o:o + i.size]
    w("  %06X  %-12s  %s" % (i.addr, bb.hex(" "), i.text))
    if i.addr >= 0x01A5A0:
        break

print("OK ->", out)
