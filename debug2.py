"""
debug2.py - Localizar la activacion del DEBUG MODE.

Ya sabemos donde estan los strings (1 byte/caracter, banco 03):
    $038938 DEBUG MODE
    $038AEE PLAYER PATTERN TEST
    $038B6E BALL PARAMETER TEST     <-- el objetivo
    $038BEE TOURNAMENT DISP CHECK
    $038C6E COURT CHECK

El texto esta en un banco de DATOS (03). Para dibujarlo, el codigo necesita
una direccion de 24 bits completa -> tiene que aparecer como operando de
modo largo (LDA $038938 = AF 38 89 03) o en una tabla de punteros de 3 bytes.

Buscamos:
 1. El operando de 3 bytes exacto: AF 38 89 03  (LDA long)
 2. Tablas de punteros de 3 bytes que apunten a $0389xx-$038Cxx
 3. El codigo que escribe en $2100-$213F (VRAM) copiando texto -> ahi esta
    la rutina que dibuja la pantalla de debug
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom  # noqa: E402
from disasm import disasm_one  # noqa: E402

r = SNESRom(r"M:\win\Smash Tennis (Europe).sfc")
d = r.data
MIN_RUN = 12

filler = bytearray(len(d))
i = 0
while i < len(d):
    v = d[i]
    j = i
    while j < len(d) and d[j] == v:
        j += 1
    if (j - i) >= MIN_RUN:
        for k in range(i, j):
            filler[k] = 1
    i = j

DEBUG_ADDRS = [0x038938, 0x038AEE, 0x038B6E, 0x038BEE, 0x038C6E]

print('=' * 78)
print('1) OPERANDOS DE MODO LARGO que apuntan a los strings')
print('=' * 78)
# LDA long = AF lo hi bank ; STA long = 8F ; LDY long = AC
for target in DEBUG_ADDRS:
    lo, hi, bk = target & 0xFF, (target >> 8) & 0xFF, (target >> 16) & 0xFF
    print(f'\n  objetivo ${target:06X}  bytes: {lo:02X} {hi:02X} {bk:02X}')
    for op, nom in ((0xAF, 'LDA long'), (0xAC, 'LDY long'),
                    (0xA2, 'LDX long'), (0x8F, 'STA long'), (0x8C, 'STY long')):
        sec = bytes([op, lo, hi, bk])
        p, refs = -1, []
        while True:
            p = d.find(sec, p + 1)
            if p < 0:
                break
            refs.append(p)
        if refs:
            print(f'    {nom:10}: {len(refs):>3} -> '
                  f'{[f"{r.offset_to_addr(h):06X}" for h in refs[:8]]}')

print()
print('=' * 78)
print('2) TABLAS DE PUNTEROS DE 3 BYTES hacia la zona de debug')
print('=' * 78)
# una tabla seria: 03 89 38 / 03 8A EE / 03 8B 6E ... consecutive
print('  (buscando secuencia de punteros 03 8x xxfollowed por mas)')
for start in range(0, len(d) - 9):
    b = d[start + 2]
    if b != 0x03:
        continue
    n = 0
    for k in range(4):
        o = start + k * 3
        if o + 3 > len(d):
            break
        if d[o + 2] == 0x03 and 0x8900 <= ((d[o] | (d[o + 1] << 8))) <= 0x8D00:
            n += 1
    if n >= 3:
        print(f'    posible tabla @ {r.offset_to_addr(start):06X}  '
              f'({n} punteros a bank 03)')

print()
print('=' * 78)
print('3) CODIGO QUE ESCRIBE EN VRAM ($2100-$213F) - rutina de dibujo de texto')
print('=' * 78)
# Buscamos la secuencia tipica de copia de texto a VRAM:
#   STY $2115 / STY $2116 ... o escrituras a $2105,$2106,$2107
# Un enfoque mas simple: buscar escrituras a $2116-$2119 (VRAM address)
from collections import defaultdict
escrituras = defaultdict(list)
for i in range(0, len(d) - 3):
    if filler[i]:
        continue
    op = d[i]
    if op not in (0x8D, 0x9E, 0x8E, 0x9E, 0x8C, 0x9C, 0x8F):
        continue
    v = d[i + 1] | (d[i + 2] << 8)
    if 0x2100 <= v <= 0x213F:
        escrituras[v].append(i)
tot = sum(len(x) for x in escrituras.values())
print(f'  escrituras a VRAM ($2100-$213F): {tot}')
for v in sorted(escrituras):
    if len(escrituras[v]) >= 3:
        print(f'    ${v:04X}: {len(escrituras[v])} escrituras')

print()
print('=' * 78)
print('4) LECTURA DE PAD: busca $421B (pad este frame) y $4219 (pad anterior)')
print('=' * 78)
for reg, nom in ((0x421B, 'PAD nuevo'), (0x4219, 'PAD anterior'),
                 (0x421A, 'pad directo 1'), (0x421C, 'pad directo 2'),
                 (0x421D, 'pad directo 3'), (0x421E, 'pad directo 4')):
    lo, hi = reg & 0xFF, (reg >> 8) & 0xFF
    n = 0
    where = []
    for i in range(0, len(d) - 3):
        if d[i] in (0xAF, 0x8F) and d[i + 1] == lo and d[i + 2] == hi:
            n += 1
            where.append(r.offset_to_addr(i))
    print(f'  ${reg:04X} ({nom}): {n} accesos')
    if n and n <= 20:
        for a in where[:10]:
            print(f'      {a:06X}')