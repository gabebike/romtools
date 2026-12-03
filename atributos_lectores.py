"""atributos_lectores.py - Nombra los atributos por personaje.

Preguntas:
 1. Que lee el INIT al principio ($01:A0D8..$A0EF)? -> campos $0C..$2A
 2. Quien LEE en runtime las copias en WRAM?
      $100C,Y  <- $0A     $101E,Y <- $0D<<4   $1022,Y <- $0E<<4
      $1078..$1084 <- $2B..$31 *4             $10A2..$10AA <- $32..$36
      $10B6,Y  <- $0B     $1010,Y <- $09*4 (tabla $81A22F)
 3. Despues nombramos: para CADA offset leido, que magnitud de juego es.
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


def disasm(addr, n, titulo):
    print()
    print("=" * 84)
    print(titulo)
    print("=" * 84)
    ins = disasm_range(d, r.to_offset, r.offset_to_addr, off(addr), n)
    for i in ins:
        o = off(i.addr)
        print(f"  {i.addr:06X}  {d[o:o+i.size].hex(' '):<14}  {i.text}")


# 1) arranque del init: $01:A0D8..$A0EF (antes de lo ya visto)
disasm(0x01A0A0, 74, "1) $01:A0A0..A0EF - arranque del init de personaje")


# 2) lectores de las copias en WRAM
print()
print("=" * 84)
print("2) LECTORES EN RUNTIME DE LAS COPIAS EN WRAM (B9 xx 10)")
print("=" * 84)
targets = {
    0x100C: "$100C,Y <- P+$0A",
    0x101E: "$101E,Y <- (P+$0D)<<4",
    0x1022: "$1022,Y <- (P+$0E)<<4",
    0x1010: "$1010,Y <- (P+$09)*4 [tabla $81A22F]",
    0x1078: "$1078,Y <- (P+$2B)*4",
    0x107A: "$107A,Y <- (P+$2C)*4",
    0x107C: "$107C,Y <- (P+$2D)*4",
    0x107E: "$107E,Y <- (P+$2E)*4",
    0x1080: "$1080,Y <- (P+$2F)*4",
    0x1082: "$1082,Y <- P+$30",
    0x1084: "$1084,Y <- P+$31",
    0x10A2: "$10A2,Y <- P+$32",
    0x10A4: "$10A4,Y <- P+$36",
    0x10A6: "$10A6,Y <- P+$34",
    0x10A8: "$10A8,Y <- P+$35",
    0x10AA: "$10AA,Y <- P+$33",
    0x10B6: "$10B6,Y <- P+$0B",
}
for addr, desc in sorted(targets.items()):
    pat = bytes([0xB9, addr & 0xFF, (addr >> 8) & 0xFF])
    hits = []
    i = 0
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        hits.append(i)
        i += 1
    # filtrar a bancos de codigo
    cod = [h for h in hits if h // 0x8000 in (0x00, 0x01, 0x02, 0x03, 0x06, 0x07, 0x08, 0x09, 0x0A)]
    print(f"\n  {desc}: {len(hits)} hits ({len(cod)} en bancos de codigo)")
    for h in cod[:8]:
        a = r.offset_to_addr(h)
        ins = disasm_range(d, r.to_offset, r.offset_to_addr, h - 6, 10)
        print(f"    --- ${a:06X} ---")
        for x in ins:
            o2 = off(x.addr)
            mark = '>>' if x.addr == a else '  '
            print(f"    {mark} {x.addr:06X}  {d[o2:o2+x.size].hex(' '):<14}  {x.text}")

# 3) donde se usa la tabla $81A22F (indexada por P+$09)
disasm(0x01A182, 30, "3) $01:A182.. - P+$09 indexa $81A22F (¿graphics/frames?)")
