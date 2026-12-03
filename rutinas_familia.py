"""rutinas_familia.py - Desensambla las rutinas de familia en $01:B0A0..$B1A0
y muestra como cada indice de $10B8 (despacho) llega a su slot de la tabla
de parametros $7E:8601.

Pregunta: los 13 slots no documentados de $01:8601..$86B0, ¿son variaciones
reales alcanzables por el despacho?  Si una rutina apunta a ellos, SI.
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


print("=" * 84)
print("1) RUTINAS $01:B0A0..$B1A0 (el despacho de familias)")
print("=" * 84)
ins = disasm_range(d, r.to_offset, r.offset_to_addr, off(0x01B0A0), 150)
for i in ins:
    o = off(i.addr)
    print(f"  {i.addr:06X}  {d[o:o+i.size].hex(' '):<12}  {i.text}")

print()
print("=" * 84)
print("2) TODOS LOS PATRONES DE PUNTERO A LA TABLA DE PARAMETROS")
print("=" * 84)
# LDA #$8601+4k  -> bytes A9 lo hi ; o LDX # ; o PHA con valor $86xx
# barrido: LDA/LDX/LDY inmediato 16-bit con valor $8601..$86B0
import struct
pat = [(b'\xa9', 'LDA #'), (b'\xa2', 'LDX #'), (b'\xa0', 'LDY #')]
for p, nom in pat:
    i = 0
    while True:
        i = d.find(p, i)
        if i < 0:
            break
        if i + 2 < len(d):
            v = d[i + 1] | (d[i + 2] << 8)
            if 0x8601 <= v <= 0x86B0 and (v - 0x8601) % 4 == 0:
                a = r.offset_to_addr(i)
                if a >> 16 in (0x01, 0x00):
                    k = (v - 0x8601) // 4
                    print(f"  ${a:06X}  {nom} ${v:04X}  -> slot {k}")
        i += 1

print()
print("=" * 84)
print("3) LLAMADAS AL PRNG: patrones globales")
print("=" * 84)
for p, nom in [(b'\x20\x0b\x8b', 'JSR $8B0B'),
               (b'\x22\x0b\x8b\x00', 'JSL $008B0B'),
               (b'\x22\x0b\x8b\x80', 'JSL $808B0B')]:
    n = 0
    bancos = set()
    i = 0
    while True:
        i = d.find(p, i)
        if i < 0:
            break
        n += 1
        bancos.add(i // 0x8000)
        i += 1
    print(f"  {nom}: {n} hits, bancos {sorted(bancos)}")

# ¿que hay realmente en $00:8B0B (file 0x0B0B)?
o = 0x0B0B
print(f"\n  bytes en file $0B0B ($00:8B0B): {d[o:o+16].hex(' ')}")
ins = disasm_range(d, r.to_offset, r.offset_to_addr, o, 8)
for i in ins:
    oo = off(i.addr)
    print(f"  {i.addr:06X}  {d[oo:oo+i.size].hex(' '):<12}  {i.text}")
