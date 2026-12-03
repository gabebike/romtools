"""lectores_1074.py - Los lectores de campos del registro usan el patron
`LDA $1074,Y` (= P) + `ADC #$offset`.  Este script busca todos los
`ADC #$00nn` con nn en $10..$26 que siguen a `LDA $1074,Y` (b9 74 10),
para dar semantica al bloque P+$10..$26.  Tambien da contexto de
$01816C (el unico hit abs,Y del barrido previo).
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

# --- 1) patrones b9 74 10 (LDA $1074,Y) seguidos de 69 nn 00 (ADC #$nn) ---
print("=" * 96)
print("LECTORES VIA $1074,Y (P) + ADC #$offset")
print("=" * 96)
pat = bytes((0xB9, 0x74, 0x10))
i = 0
hits = []
while True:
    i = d.find(pat, i)
    if i < 0:
        break
    a = r.offset_to_addr(i)
    if (a >> 16) in (0x00, 0x01, 0x02, 0x03):
        # busca ADC #$00nn en los 12 bytes siguientes
        for j in range(i + 3, min(i + 14, len(d) - 2)):
            if d[j] == 0x69 and d[j + 2] == 0x00:
                nn = d[j + 1]
                hits.append((a, r.offset_to_addr(j), nn))
                break
    i += 1

por_campo: dict[int, list[int]] = {}
for a, aj, nn in sorted(hits):
    por_campo.setdefault(nn, []).append(a)
    marca = "  <== bloque 10..26" if 0x10 <= nn <= 0x26 else ""
    print(f"  ${a:06X}: LDA $1074,Y ; ADC #${nn:02X}{marca}")

print()
print("resumen por offset:")
for nn in sorted(por_campo):
    dir_ = " (bloque $10..$26)" if 0x10 <= nn <= 0x26 else ""
    print(f"  +${nn:02X}: {len(por_campo[nn]):>2} sitios  "
          f"{['$%06X' % x for x in por_campo[nn]]}{dir_}")

# --- 2) contexto de $01816C ---
print()
print("=" * 96)
print("CONTEXTO $01816C (unico hit abs,Y del barrido $00nn,Y)")
print("=" * 96)
for x in disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(0x018150), 0x50):
    o = r.to_offset(x.addr)
    b = d[o:o + x.size]
    mark = ">>" if x.addr == 0x01816C else "  "
    extra = ""
    if b[0] == 0xB9 and b[2] == 0x00:
        extra = f"  ; lee WRAM ${b[1]:02X},Y"
    print(f"  {mark} {x.addr:06X}  {b.hex(' '):<14}  {x.text}{extra}")

# --- 3) tambien: LDA $1074,Y + CLC + ADC sin immediate directa
# (por si usan tabla) -- no hace falta; el caso comun es el immediate.
