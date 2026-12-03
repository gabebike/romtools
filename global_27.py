"""global_27.py - Busca lectores de los campos $27..$2A del registro en
TODOS los bancos (init alternativo, menu, IA).
Patrones: BD 27 00 (LDA $0027,X), 69 27 00 (ADC #$0027), 69 27 (8-bit),
          B5 27 (LDA $27 dp), 27 (LDA [$27]) ...
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom          # noqa: E402
from disasm import disasm_range   # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data


def off(a):
    return r.to_offset(a)


def show(h, antes=6, n=8):
    a = r.offset_to_addr(h)
    ins = disasm_range(d, r.to_offset, r.offset_to_addr, h - antes, n)
    print(f"    --- ${a:06X} (banco {h // 0x8000:02X}) ---")
    for x in ins:
        o2 = off(x.addr)
        mark = '>>' if x.addr == a else '  '
        print(f"    {mark} {x.addr:06X}  {d[o2:o2+x.size].hex(' '):<14}  {x.text}")


for k in (0x27, 0x28, 0x29, 0x2A):
    print("=" * 84)
    print(f"CAMPO P+${k:02X}")
    print("=" * 84)
    pats = [
        (bytes([0xBD, k, 0x00]), "LDA $%02X,X" % k),
        (bytes([0x69, k, 0x00]), "ADC #$%02X (16b)" % k),
        (bytes([0x69, k]), "ADC #$%02X (8b)" % k),
        (bytes([0xC9, k, 0x00]), "CMP #$%02X" % k),
        (bytes([0xA9, k, 0x00]), "LDA #$%02X" % k),
        (bytes([0xF9, k, 0x00]), "SBC abs,Y $%02X" % k),
        (bytes([0x79, k, 0x00]), "ADC abs,Y $%02X" % k),
    ]
    for pat, nom in pats:
        hits = []
        i = 0
        while True:
            i = d.find(pat, i)
            if i < 0:
                break
            # bancos de codigo, y direccion con bajo byte = k (abs)
            if i // 0x8000 in (0x00, 0x01, 0x02, 0x03, 0x06, 0x07, 0x08, 0x09, 0x0A):
                hits.append(i)
            i += 1
        # para LDA/ADC abs (BD/69/C9/A9/F9/79 con 3 bytes) el bajo debe ser k
        if hits:
            print(f"  {nom}: {len(hits)}")
            for h in hits[:6]:
                show(h)

# tambien: busca B9 27 10 / B9 28 10 ... (WRAM $1027 etc - por si copian ahi)
print()
print("=" * 84)
print("COPIAS A WRAM $1027..$102A (por si el init los guarda ahi)")
print("=" * 84)
for k in (0x27, 0x28, 0x29, 0x2A):
    for op in (0x99, 0xB9, 0x9D):
        pat = bytes([op, k, 0x10])
        hits = []
        i = 0
        while True:
            i = d.find(pat, i)
            if i < 0:
                break
            if i // 0x8000 in (0x00, 0x01, 0x02, 0x03, 0x06, 0x07, 0x08, 0x09, 0x0A):
                hits.append(i)
            i += 1
        if hits:
            nom = {0x99: "STA", 0xB9: "LDA", 0x9D: "STA,X"}[op]
            print(f"  {nom} ${k:02X}10: {len(hits)}")
            for h in hits[:6]:
                show(h)
