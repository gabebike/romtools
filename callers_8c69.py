"""callers_8c69.py - Localiza los llamadores de $028C69 (render 4x2 tiles
desde registro+$00), de $028CA5 y de $02B5A1, y desensambla su contexto
para saber que pantalla dibuja y con que X/Y.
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


def busca_callers(tgt: int, label: str) -> None:
    print("=" * 96)
    print(f"CALLERS de ${tgt:04X} ({label})")
    print("=" * 96)
    for i in range(len(d) - 3):
        b = d[i]
        if b in (0x20, 0x22, 0x4C, 0xDC, 0xFC):  # JSR/JSL/JMP abs/long-ish
            if b == 0x22:
                continue
            t = d[i + 1] | (d[i + 2] << 8)
            if t == tgt:
                a = r.offset_to_addr(i)
                if (a >> 16) in (0x00, 0x01, 0x02, 0x03):
                    print(f"  ${a:06X}: opcode {b:02X}")
    # JSL $xx8C69 (22 69 8c 00)
    pat = bytes((0x22, tgt & 0xFF, (tgt >> 8) & 0xFF))
    i = 0
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        a = r.offset_to_addr(i)
        if (a >> 16) in (0x00, 0x01, 0x02, 0x03):
            print(f"  ${a:06X}: JSL ${tgt:04X} (banco {(d[i+3] if i+3 < len(d) else 0):02X})")
        i += 1


def bloque(addr: int, antes: int = 0x30, tam: int = 0x50) -> None:
    print()
    print("=" * 96)
    print(f"BLOQUE ${addr:06X}")
    print("=" * 96)
    o0 = r.to_offset(addr)
    print(f"  bytes previos: {d[o0 - antes:o0].hex(' ')}")
    for x in disasm_range(d, r.to_offset, r.offset_to_addr, o0, tam):
        o2 = r.to_offset(x.addr)
        mark = '>>' if x.addr == addr else '  '
        print(f"  {mark} {x.addr:06X}  {d[o2:o2 + x.size].hex(' '):<14}  {x.text}")


busca_callers(0x8C69, "render nombre 4x2")
busca_callers(0x8CA5, "render nombre variante Y")
busca_callers(0x8C08, "render hex")
busca_callers(0x8B15, "JSL numero->texto")

for a in (0x02B560, 0x02B5A1, 0x02B5A4):
    bloque(a)
