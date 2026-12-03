"""caller_despacho.py - Quien llama al despacho y como se calcula la direccion
final, y quien escribe los campos por personaje $1074/$1078/$107A.

Hallazgo de rutinas_familia.py:
  SENSYU (idx 0-3)  -> $1074,Y + $17/$1B/$1F/$23     (¡por personaje!)
  KYOUTUU(idx 4-7)  -> $8601/$8605/$8609/$860D        (fijo)
  volleys           -> $8631+$107A / $8645+$107A / $8611+$1078 / $8621+$1078
Preguntas:
 1. Que es $1074,Y: direccion base (16 bits) o desplazamiento pequeno?
 2. Como usa el caller el valor devuelto (A) para leer los 4 bytes?
 3. Quien escribe $1074/$1078/$107A por personaje?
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
        print(f"  {i.addr:06X}  {d[o:o+i.size].hex(' '):<12}  {i.text}")


# 1) tabla de salto completa
print("=" * 84)
print("1) TABLA DE SALTO $01:B061 - 32 entradas")
print("=" * 84)
FAM = ['SENSYU', 'SENSYU', 'SENSYU', 'SENSYU',
       'KYOUTUU', 'KYOUTUU', 'KYOUTUU', 'KYOUTUU',
       'VOLLEY(L)', 'VOLLEY(L)', 'VOLLEY(L)', 'VOLLEY(L)',
       'L-VOLLEY', 'L-VOLLEY', 'L-VOLLEY', 'L-VOLLEY',
       'H-VOLLEY', 'H-VOLLEY', 'H-VOLLEY', 'H-VOLLEY',
       'SMASH', 'SMASH', 'SERVICE', 'SERVICE']
t = off(0x01B061)
for i in range(32):
    v = d[t + 2 * i] | (d[t + 2 * i + 1] << 8)
    fam = FAM[i] if i < 24 else '(fuera de 0..23)'
    print(f"    [{i:2d}]  ${v:04X}   {fam}")

# 2) el caller: $01:B000..$B0A0
disasm(0x01B000, 70, "2) CALLER $01:B000..$B0A0 (usa el valor de A)")

# 3) escrituras a los campos por personaje
print()
print("=" * 84)
print("3) ESCRITURAS a $1074 / $1078 / $107A (campos por personaje)")
print("=" * 84)
patrones = [
    (b'\x99\x74\x10', 'STA $1074,Y'),
    (b'\x8d\x74\x10', 'STA $1074'),
    (b'\x99\x78\x10', 'STA $1078,Y'),
    (b'\x8d\x78\x10', 'STA $1078'),
    (b'\x99\x7a\x10', 'STA $107A,Y'),
    (b'\x8d\x7a\x10', 'STA $107A'),
    (b'\x99\x2f\x10', 'STA $102F,Y'),
    (b'\x8d\x2f\x10', 'STA $102F'),
]
for pat, nom in patrones:
    hits = []
    i = 0
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        hits.append(i)
        i += 1
    print(f"  {nom}: {len(hits)} hits")
    for h in hits[:10]:
        a = r.offset_to_addr(h)
        print(f"    ${a:06X} (bank {h // 0x8000:02X})")

# contexto de cada STA $1074 (los que importan: bancos de codigo 00..07)
print()
print("  -- contexto de STA $1074 / $1078 / $107A --")
for pat, nom in [(b'\x99\x74\x10', 'STA $1074,Y'),
                 (b'\x8d\x74\x10', 'STA $1074'),
                 (b'\x99\x78\x10', 'STA $1078,Y'),
                 (b'\x8d\x78\x10', 'STA $1078'),
                 (b'\x99\x7a\x10', 'STA $107A,Y'),
                 (b'\x8d\x7a\x10', 'STA $107A')]:
    i = 0
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        if i // 0x8000 in (0x00, 0x01, 0x02, 0x03, 0x06, 0x07, 0x08, 0x09):
            a = r.offset_to_addr(i)
            ins = disasm_range(d, r.to_offset, r.offset_to_addr, i - 20, 14)
            print()
            print(f"  --- {nom} en ${a:06X} ---")
            for x in ins:
                o2 = off(x.addr)
                mark = '>>' if x.addr == a else '  '
                print(f"  {mark} {x.addr:06X}  {d[o2:o2+x.size].hex(' '):<14}"
                      f"  {x.text}")
        i += 1

# 4) ¿de donde sale el valor?  busca LDA de una tabla seguida de STA $1074
#    (patron: LDA $xxxx,X / STA $1074,Y)
print()
print("=" * 84)
print("4) LDA abs,X seguido de STA $1074,Y en 8 bytes")
print("=" * 84)
i = 0
while True:
    i = d.find(b'\x99\x74\x10', i)
    if i < 0:
        break
    if i // 0x8000 in (0x00, 0x01, 0x02, 0x03, 0x06, 0x07):
        # mira 16 bytes antes: ¿hay LDA $abs,X (BD lo hi) o LDA $abs (AD)?
        win = d[max(0, i - 16):i]
        for k in range(len(win) - 2):
            if win[k] in (0xBD, 0xAD, 0xB9, 0xA9) and win[k + 1] | (win[k + 2] << 8) > 0x8000:
                a = r.offset_to_addr(max(0, i - 16) + k)
                print(f"  posible fuente en ${a:06X}: "
                      f"{win[k]:02X} {win[k+1]:02X} {win[k+2]:02X}")
    i += 1
