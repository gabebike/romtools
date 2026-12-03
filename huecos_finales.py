"""huecos_finales.py - Cierra:
 1) referencias a $B18B/$B195 (bloques P+$0F/$13) en cualquier banco
 2) escritores de $10B8,Y (tipo de golpe -> indice del despacho)
 3) lectores de P+$27..$2A con otros patrones (BD 27 00 / BF ... )
 4) contexto de $01:A9AB (uso de $101E/$1022 = atributo $0D/$0E)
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


def ctx(h, antes=6, n=9, tag=""):
    a = r.offset_to_addr(h)
    ins = disasm_range(d, r.to_offset, r.offset_to_addr, h - antes, n)
    print(f"    --- {tag}${a:06X} ---")
    for x in ins:
        o2 = off(x.addr)
        mark = '>>' if x.addr == a else '  '
        print(f"    {mark} {x.addr:06X}  {d[o2:o2+x.size].hex(' '):<14}  {x.text}")


# 1) words a B18B / B195 en cualquier banco
print("=" * 84)
print("1) REFERENCIAS (word) A $B18B / $B195 EN CUALQUIER BANCO")
print("=" * 84)
for tgt, nom in ((0xB18B, "P+$0F"), (0xB195, "P+$13"),
                 (0xB189, "previo $B189"), (0xB193, "previo $B193")):
    word = bytes([tgt & 0xFF, (tgt >> 8) & 0xFF])
    hits = []
    i = 0
    while True:
        i = d.find(word, i)
        if i < 0:
            break
        hits.append(i)
        i += 1
    print(f"\n  ${tgt:04X} ({nom}): {len(hits)} words")
    for h in hits[:12]:
        b = h // 0x8000
        a = r.offset_to_addr(h)
        par = "par" if (h & 1) == 0 else "impar"
        print(f"    ${a:06X} (banco {b:02X}, {par})")


# 2) escritores de $10B8,Y  (99 B8 10) y de $10B8,X (9D B8 10)
print()
print("=" * 84)
print("2) ESCRITORES DE $10B8 (tipo de golpe -> indice despacho)")
print("=" * 84)
for pat, nom in ((b'\x99\xb8\x10', "STA $10B8,Y"),
                 (b'\x9d\xb8\x10', "STA $10B8,X"),
                 (b'\x8d\xb8\x10', "STA $10B8"),
                 (b'\xb9\xb8\x10', "LDA $10B8,Y"),
                 (b'\x9e\xb8\x10', "STZ $10B8,X")):
    hits = []
    i = 0
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        if i // 0x8000 in CODE_BANKS:
            hits.append(i)
        i += 1
    print(f"\n  {nom}: {len(hits)}")
    for h in hits[:20]:
        ctx(h, 7, 8, "")


# 3) lectores de P+$27..$2A con otros patrones
print()
print("=" * 84)
print("3) OTROS PATRONES PARA P+$27..$2A")
print("=" * 84)
for k in (0x27, 0x28, 0x29, 0x2A):
    for op, nom in ((b'\xbd', "LDA abs,X"), (b'\xb5', "LDA dp,X"),
                    (b'\xa1', "LDA (dp,X)"), (b'\xb1', "LDA (dp),Y"),
                    (b'\x79', "ADC abs,Y"), (b'\xd9', "SBC abs,Y")):
        pat = bytes([op[0], k, 0x00])
        hits = []
        i = 0
        while True:
            i = d.find(pat, i)
            if i < 0:
                break
            if i // 0x8000 in (0x01,):
                hits.append(i)
            i += 1
        if hits:
            print(f"  P+${k:02X} via {nom}: {len(hits)} en bank 01")
            for h in hits[:4]:
                ctx(h, 5, 7, "")


# 4) contexto de A9AB (uso de $101E/$1022)
print()
print("=" * 84)
print("4) $01:A980..A9E0 - uso de $101E/$1022 (atributos $0D/$0E)")
print("=" * 84)
ins = disasm_range(d, r.to_offset, r.offset_to_addr, off(0x01A980), 0x60)
for i in ins:
    o = off(i.addr)
    print(f"  {i.addr:06X}  {d[o:o+i.size].hex(' '):<14}  {i.text}")
