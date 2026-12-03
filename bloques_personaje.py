"""bloques_personaje.py - Cierra los huecos y monta la tabla final.

1) Quien llama a $01:B18B / $01:B195 (bloques P+$0F y P+$13)?
2) Lectores de P+$27..$2A  (LDA $1074,Y / CLC / ADC #$0027..)
3) Tabla FINAL por personaje V=0..25:
      - id personaje ($0C)
      - 6 bloques de 4 bytes ($0F,$13,$17,$1B,$1F,$23)
      - offsets familia $2B..$2F -> slots $86xx resueltos
      - atributos $0D/$0E (pos home), $30..$36 (umbrales), flags $08/$09/$0A/$0B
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
CODE_BANKS = {0x00, 0x01, 0x02, 0x03, 0x06, 0x07, 0x08, 0x09, 0x0A, 0x0B}


def off(a):
    return r.to_offset(a)


# 1) llamadas a B18B / B195
print("=" * 84)
print("1) REFERENCIAS A $01:B18B (P+$0F) y $01:B195 (P+$13)")
print("=" * 84)
for tgt, nom in ((0x01B18B, "P+$0F"), (0x01B195, "P+$13"),
                 (0x01B0ED, "P+$17"), (0x01B0F5, "P+$1B"),
                 (0x01B0FD, "P+$1F"), (0x01B105, "P+$23")):
    pat = bytes([0x20, tgt & 0xFF, (tgt >> 8) & 0xFF])  # JSR
    pat2 = bytes([0x4C, tgt & 0xFF, (tgt >> 8) & 0xFF])  # JMP
    # tambien como PALABRA en tablas de salto (banco 01: $8000..$FFFF -> off 0x8000..)
    word = bytes([tgt & 0xFF, (tgt >> 8) & 0xFF])
    hits = []
    for p in (pat, pat2):
        i = 0
        while True:
            i = d.find(p, i)
            if i < 0:
                break
            if i // 0x8000 in CODE_BANKS:
                hits.append(i)
            i += 1
    words = []
    i = 0
    while True:
        i = d.find(word, i)
        if i < 0:
            break
        # solo en banco 01 y como entrada par de tabla (offset par relativo a $8000)
        if 0x8000 <= i < 0x10000 and (i - 0x8000) % 2 == 0:
            words.append(i)
        i += 1
    print(f"\n  {nom} (${tgt:04X}): {len(hits)} JSR/JMP, {len(words)} words en tablas")
    for h in hits[:6]:
        a = r.offset_to_addr(h)
        ins = disasm_range(d, r.to_offset, r.offset_to_addr, h - 8, 7)
        print(f"    --- JSR/JMP ${a:06X} ---")
        for x in ins:
            o2 = off(x.addr)
            mark = '>>' if x.addr == a else '  '
            print(f"    {mark} {x.addr:06X}  {d[o2:o2+x.size].hex(' '):<14}  {x.text}")
    for h in words[:10]:
        print(f"    word en ${r.offset_to_addr(h):06X} "
              f"(idx tabla={(h - 0x8000) // 2})")

# 2) lectores de P+$27..$2A
print()
print("=" * 84)
print("2) LECTORES DE P+$27..$2A (b9 74 10 / 18 / 69 27..2a 00)")
print("=" * 84)
for k in (0x27, 0x28, 0x29, 0x2A, 0x25, 0x26, 0x24, 0x14, 0x10, 0x12):
    pat = bytes([0xB9, 0x74, 0x10, 0x18, 0x69, k, 0x00])
    i = 0
    hits = []
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        if i // 0x8000 in CODE_BANKS:
            hits.append(i)
        i += 1
    print(f"  P+${k:02X}: {len(hits)} lectores directos"
          + ("" if hits else "  <-- NADIE lo lee asi"))
    for h in hits[:6]:
        a = r.offset_to_addr(h)
        ins = disasm_range(d, r.to_offset, r.offset_to_addr, h - 6, 8)
        print(f"    --- ${a:06X} ---")
        for x in ins:
            o2 = off(x.addr)
            mark = '>>' if x.addr == a else '  '
            print(f"    {mark} {x.addr:06X}  {d[o2:o2+x.size].hex(' '):<14}  {x.text}")

# 3) tabla final
print()
print("=" * 84)
print("3) TABLA FINAL POR PERSONAJE")
print("=" * 84)
PTR = 0x018000  # tabla de punteros 16 bits
SLOT_BASE = 0x018601


def reg(v):
    # puntero 16 bits little endian en $01:8000+2V -> direccion $8xxx del banco 01
    o = off(0x018000 + 2 * v)
    return d[o] | (d[o + 1] << 8)


def rb(addr):
    # P esta en bank 01 ($01:P) -> file = 0x8000 + (P & 0x7FFF)
    return d[0x8000 + (addr & 0x7FFF)]


def blk(addr, n=4):
    return " ".join(f"{rb(addr + i):02X}" for i in range(n))


# offsets familia -> slot base + 4*valor
def slot(base, off4):
    return base + off4


print(f"{'V':>2} {'id':>3} | {'$0F':<11} {'$13':<11} {'$17':<11} {'$1B':<11} "
      f"{'$1F':<11} {'$23':<11} | fam $2B..$2F (idx slot) | $0D $0E | $30 $31 "
      f"| $32 $33 $34 $35 $36 | $08 $09 $0A $0B")
for v in range(26):
    p = reg(v)
    cid = rb(p + 0x0C)
    b = [blk(p + k) for k in (0x0F, 0x13, 0x17, 0x1B, 0x1F, 0x23)]
    fam = [rb(p + k) for k in (0x2B, 0x2C, 0x2D, 0x2E, 0x2F)]
    at = [rb(p + k) for k in (0x0D, 0x0E)]
    fl = [rb(p + k) for k in (0x30, 0x31)]
    um = [rb(p + k) for k in (0x32, 0x33, 0x34, 0x35, 0x36)]
    f8 = [rb(p + k) for k in (0x08, 0x09, 0x0A, 0x0B)]
    print(f"{v:2d} {cid:3X} | {b[0]:<11} {b[1]:<11} {b[2]:<11} {b[3]:<11} "
          f"{b[4]:<11} {b[5]:<11} | {fam} | {at[0]:02X} {at[1]:02X} | "
          f"{fl[0]:02X} {fl[1]:02X} | {um[0]:02X} {um[1]:02X} {um[2]:02X} "
          f"{um[3]:02X} {um[4]:02X} | {f8[0]:02X} {f8[1]:02X} {f8[2]:02X} {f8[3]:02X}")

# 4) slots resueltos por personaje para cada familia
print()
print("=" * 84)
print("4) SLOTS $86xx RESUELTOS POR PERSONAJE (familias con offset)")
print("=" * 84)
print("  famA: $8611+$1078(P+$2B*4) / $8621+$1078 / $8631+$107A(P+$2C*4) / "
      "$8645+$107A")
print("  famB: $8661+$107C(P+$2D*4) / $8671+$107C")
print("  famC: $8681+$107E(P+$2E*4) / $8691+$107E")
print("  famD: $86A1+$1080(P+$2F*4)")
print()
for v in range(26):
    p = reg(v)
    cid = rb(p + 0x0C)
    f2b, f2c, f2d, f2e, f2f = (rb(p + k) for k in (0x2B, 0x2C, 0x2D, 0x2E, 0x2F))
    s = []
    s.append(f"$8611+{f2b * 4:02X}=${0x8611 + f2b * 4:04X}")
    s.append(f"$8621+{f2b * 4:02X}=${0x8621 + f2b * 4:04X}")
    s.append(f"$8631+{f2c * 4:02X}=${0x8631 + f2c * 4:04X}")
    s.append(f"$8645+{f2c * 4:02X}=${0x8645 + f2c * 4:04X}")
    s.append(f"$8661+{f2d * 4:02X}=${0x8661 + f2d * 4:04X}")
    s.append(f"$8671+{f2d * 4:02X}=${0x8671 + f2d * 4:04X}")
    s.append(f"$8681+{f2e * 4:02X}=${0x8681 + f2e * 4:04X}")
    s.append(f"$8691+{f2e * 4:02X}=${0x8691 + f2e * 4:04X}")
    s.append(f"$86A1+{f2f * 4:02X}=${0x86A1 + f2f * 4:04X}")
    print(f"  V{v:2d} id{cid:02X}  " + " ".join(s))
