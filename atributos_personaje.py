"""atributos_personaje.py - Enumera TODOS los campos del registro por personaje
y el mapeo personaje -> registro.

Ya sabemos ($01:A0D8..):
    char = $1070,Y -> V = WRAM[$0110+2*char] -> P = ROM[$01:8000+2*V]
    26 registros de 55 bytes en $806B + n*$37
    P+$17/$1B/$1F/$23 = SENSYU (drive especial) POR PERSONAJE
    P+$2B..$2F = offsets de familia x4 para la tabla $8601..$86B0

Preguntas:
 1. Que OTROS campos lee el init ($A14C en adelante)?
 2. Quien escribe $0110 (mapeo por defecto personaje -> V)?
 3. Quien LEE $1074,Y (para ver que campos se usan en runtime)?
 4. Tabla $BBD0 (indice del menu -> slot).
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


# 1) resto del init
disasm(0x01A14C, 60, "1) $01:A14C.. - resto de campos del registro P")

# 2) quien escribe $0110
disasm(0x00EF00, 44, "2) $00:EF00.. - init de WRAM $0110 (mapeo char->V)")

# 3) lector de $1074,Y en runtime
print()
print("=" * 84)
print("3) TODAS las lecturas de $1074,Y (LDA $1074,Y = B9 74 10)")
print("=" * 84)
i = 0
hits = []
while True:
    i = d.find(b'\xb9\x74\x10', i)
    if i < 0:
        break
    hits.append(i)
    i += 1
print(f"  {len(hits)} hits")
for h in hits:
    a = r.offset_to_addr(h)
    print(f"    ${a:06X} (bank {h // 0x8000:02X})")

print()
print("  -- contexto de los que estan en bancos de codigo --")
for h in hits:
    if h // 0x8000 in (0x00, 0x01, 0x02, 0x03, 0x06, 0x07, 0x08, 0x09):
        a = r.offset_to_addr(h)
        ins = disasm_range(d, r.to_offset, r.offset_to_addr, h - 8, 16)
        print()
        print(f"  --- ${a:06X} ---")
        for x in ins:
            o2 = off(x.addr)
            mark = '>>' if x.addr == a else '  '
            print(f"  {mark} {x.addr:06X}  {d[o2:o2+x.size].hex(' '):<14}"
                  f"  {x.text}")

# 4) tabla $BBD0 (bank 02, porque LDY $BBD0,X esta en $02BC5B)
print()
print("=" * 84)
print("4) TABLA $02:BBD0 (indice de menu -> slot) - 32 palabras")
print("=" * 84)
o = off(0x02BBD0)
for k in range(32):
    v = d[o + 2 * k] | (d[o + 2 * k + 1] << 8)
    print(f"    [{k:2d}] = ${v:04X} ({v})")

# 5) donde se elige el personaje en el menu (bank 02)
disasm(0x02BC40, 34, "5) $02:BC40.. - seleccion de personaje (escribe $0110,Y)")
disasm(0x02EF50, 34, "5b) $02:EF50.. - otra escritura de $0110,Y")
