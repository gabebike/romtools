"""personajes_registro.py - Localiza el REGISTRO POR PERSONAJE P y sus campos.

Cadena descubierta en caller_despacho.py ($01:A0D8..$A13F):
    char  = $1070,Y                 (indice de personaje del jugador)
    V     = WRAM[$0110 + 2*char]    (16 bits)
    P     = ROM[$01:8000 + 2*V]     (puntero de 16 bits)
    $1074,Y = P                     -> SENSYU usa P+$17/$1B/$1F/$23
    $1078,Y = byte(P+$2B) * 4       -> offset familia KYOUTUU / volley bajo
    $107A,Y = byte(P+$2C) * 4       -> offset familia volley
    byte(P+$0B) -> $10B6,Y          (16 bits)
    byte(P+$0D) -> leido con AND #$00FF

Preguntas:
 1. Que hay en $01:8000 (tabla de punteros) y a que apunta?
 2. Quien escribe WRAM $0110..  (el personaje elegido)?
 3. Como es el registro P crudo (campos)?
 4. Rutinas $B11C (SMASH), $B13A (SERVICE) y los destinos de los indices
    24..31 de la tabla de salto.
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


# 1) bytes crudos del caller (alinear bien)
print("=" * 84)
print("1) CRUDOS $01:B03C..$B056")
print("=" * 84)
o = off(0x01B03C)
for k in range(0, 0x1C, 16):
    a = 0x01B03C + k
    print(f"  {a:06X}  {d[o+k:o+k+16].hex(' ')}")
disasm(0x01B049, 8, "1b) desde $B049 (lo que ve el RTS del despacho)")

# 2) SMASH / SERVICE / indices 24..31
disasm(0x01B10D, 60, "2) $01:B10D.. (SMASH $B11C, SERVICE $B13A, idx 24..31)")

# 3) tabla de punteros en $01:8000
print()
print("=" * 84)
print("3) TABLA DE PUNTEROS en $01:8000 (16 bits LE) - primeras 140 palabras")
print("=" * 84)
o = off(0x018000)
for k in range(0, 140):
    v = d[o + 2 * k] | (d[o + 2 * k + 1] << 8)
    marca = ''
    if 0x8000 <= v <= 0xFFFF:
        marca = ' <- apunta al ROM'
    if k < 64 or marca:
        print(f"    V={k:3d}  [$01:{0x8000+2*k:04X}] = ${v:04X}{marca}")

# 4) quien escribe WRAM $0110..$0137 (20 entradas x 2)
print()
print("=" * 84)
print("4) ESCRITURAS a WRAM $0110..$0137")
print("=" * 84)
patrones = [(b'\x8d', 'STA abs'), (b'\x99', 'STA abs,Y'),
            (b'\x9d', 'STA abs,X'), (b'\x85', 'STA dp')]
for base, nom in patrones[:3]:
    hits = []
    i = 0
    while True:
        i = d.find(base, i)
        if i < 0:
            break
        if i + 2 < len(d):
            v = d[i + 1] | (d[i + 2] << 8)
            if 0x0110 <= v <= 0x0137:
                hits.append((i, v))
        i += 1
    print(f"  {nom} $0110..$0137: {len(hits)} hits")
    for h, v in hits[:14]:
        a = r.offset_to_addr(h)
        print(f"    ${a:06X} (bank {h // 0x8000:02X}) -> ${v:04X}")

# contexto de los que esten en bancos de codigo
print()
print("  -- contexto (bancos 00..09) --")
i = 0
while True:
    i = d.find(b'\x99', i)
    if i < 0:
        break
    if i + 2 < len(d):
        v = d[i + 1] | (d[i + 2] << 8)
        if 0x0110 <= v <= 0x0137 and i // 0x8000 in (0, 1, 2, 3, 6, 7, 8, 9):
            a = r.offset_to_addr(i)
            ins = disasm_range(d, r.to_offset, r.offset_to_addr, i - 16, 10)
            print()
            print(f"  --- STA ${v:04X},Y en ${a:06X} ---")
            for x in ins:
                o2 = off(x.addr)
                mark = '>>' if x.addr == a else '  '
                print(f"  {mark} {x.addr:06X}  {d[o2:o2+x.size].hex(' '):<14}"
                      f"  {x.text}")
    i += 1

# 5) registro P: volcado de $01:85C0..$86B0
print()
print("=" * 84)
print("5) CRUDOS $01:85C0..$86B0 (region de los registros)")
print("=" * 84)
o = off(0x0185C0)
for k in range(0, 0xF0, 16):
    a = 0x0185C0 + k
    txt = ''.join(chr(c) if 32 <= c < 127 else '.' for c in d[o+k:o+k+16])
    print(f"  {a:06X}  {d[o+k:o+k+16].hex(' '):<47}  {txt}")
