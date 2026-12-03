"""rutina_188.py - Localiza y desensambla la rutina de $0188xx que lee
$0000,X con X+=8 y escribe a $0500 (buffer de tilemap): probable render
de nombres/texto.  Busca JSR/JMP $88xx como entradas.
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

# 1) referencias JSR/JMP $88xx (opcode 20 / 4C con byte alto 88)
print("=" * 100)
print("LLAMADAS a $0188xx (JSR/JMP $88xx)")
print("=" * 100)
for i in range(len(d) - 2):
    if d[i] in (0x20, 0x4C, 0x22, 0x22) and d[i + 2] == 0x88:
        a = r.offset_to_addr(i)
        if (a >> 16) in (0x00, 0x01, 0x02, 0x03, 0x06, 0x07, 0x08, 0x09):
            tgt = d[i + 1] | (d[i + 2] << 8)
            if 0x8840 <= tgt <= 0x8900:
                print(f"  ${a:06X}: opcode {d[i]:02X} -> ${tgt:04X}")

# 2) desensamblado de la zona con alineacion por el bucle $0188C6
print()
print("=" * 100)
print("DESENSAMBLADO $0188A0 .. $018960 (alineado en $0188C6 hacia delante)")
print("=" * 100)
for x in disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(0x0188C6), 0x9A):
    o2 = r.to_offset(x.addr)
    print(f"  {x.addr:06X}  {d[o2:o2 + x.size].hex(' '):<16}  {x.text}")

print()
print("=" * 100)
print("DESENSAMBLADO $01895A .. $018990 (el lector $0000,X)")
print("=" * 100)
for x in disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(0x01895C), 0x40):
    o2 = r.to_offset(x.addr)
    print(f"  {x.addr:06X}  {d[o2:o2 + x.size].hex(' '):<16}  {x.text}")
