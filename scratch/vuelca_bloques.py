"""Vuelca la tabla de punteros $01:8000 y los bloques de golpes.

$1074,Y se carga con LDA $8000,X (word), X = 2*$0110[$1070,Y].
Cada bloque tiene 4 registros de 4 bytes en +$17, +$1B, +$1F, +$23.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snes import SNESRom  # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data


def u16(a):
    o = r.to_offset(a)
    return d[o] | (d[o + 1] << 8)


print("== palabras en $01:8000 ==")
punteros = []
for i in range(96):
    a = 0x018000 + 2 * i
    v = u16(a)
    punteros.append(v)
    print(f"  [{i:02d}] ${a:06X} -> ${v:04X}")

print()
print("== bloques (punteros en $8000..$8800) ==")
vistos = []
for i, v in enumerate(punteros):
    if 0x8000 <= v < 0x8800 and v not in vistos:
        vistos.append(v)
for base in vistos:
    o = r.to_offset(0x010000 + base)
    datos = d[o:o + 0x28]
    print()
    print(f"-- base ${base:04X} (indice {punteros.index(base)}) --")
    print("   " + " ".join(f"{b:02X}" for b in datos))
    for k, off in enumerate((0x17, 0x1B, 0x1F, 0x23)):
        b = datos[off:off + 4]
        print(f"   id {k} +${off:02X}: spd={b[0]:3d} b1={b[1]:3d} g1={b[2]:3d} g2={b[3]:3d}")
