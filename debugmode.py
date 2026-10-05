"""
debugmode.py - Buscar como se activa el DEBUG MODE.

Mejor camino que medir por captura de pantalla: el propio juego tiene un
"BALL PARAMETER TEST" (encontrado en bank 03 $038920) que muestra los
parametros. Si se puede activar, estan en pantalla, exactos.

Como buscar el codigo: los juegos Namco suelen comprobar una secuencia de
teclas en la pantalla de seleccion de jugador. Rastreamos la rutina que
compara el estado del pad con una constante, en el codigo de la seleccion
de personaje.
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

# filtro de relleno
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


def o(log):
    b = (log >> 16) & 0x7F
    a = log & 0xFFFF
    if a < 0x8000:
        a += 0x8000
    return b * 0x8000 + (a - 0x8000)


print('=' * 76)
print('1) DONDE SE USA EL STRING "DEBUG MODE" (bank 03 $038920)')
print('=' * 76)
# el string esta a $038920 en banco logico 03. Las cadenas de texto en
# este juego se referencian con un puntero de 16 bits -> $89xx-$8Cxx
# pero el codigo que lo usa esta en otro banco, asi que buscamos el patron
# de bytes del string en formato 1-byte/caracter
pat = b'N\x00A\x00M\x00C\x00O\x00 \x00S\x00M\x00A\x00S\x00H'
pos, hits = -1, []
while True:
    pos = d.find(pat, pos + 1)
    if pos < 0:
        break
    hits.append(pos)
print(f'  cadena encontrada en: '
      f'{[f"{r.offset_to_addr(h):06X}" for h in hits]}')

# buscar referencias: un puntero de 16 bits con el bank logico en el byte alto
# cuando se usa JSL largo = 22 lo hi bank
for h in hits:
    addr = r.offset_to_addr(h)
    bank = addr >> 16
    lo = addr & 0xFF
    hi = (addr >> 8) & 0xFF
    bk = bank & 0xFF
    print(f'\n  buscando referencias a ${addr:06X} '
          f'(lo=${lo:02X} hi=${hi:02X} bank=${bk:02X})')
    # JSL 22 lo hi bank
    sec = bytes([0x22, lo, hi, bk])
    p, refs = -1, []
    while True:
        p = d.find(sec, p + 1)
        if p < 0:
            break
        refs.append(p)
    print(f'    JSL largos: {len(refs)} -> '
          f'{[f"{r.offset_to_addr(x):06X}" for x in refs[:10]]}')
    # puntero 16-bit (tabla)
    p, refs2 = -1, []
    while True:
        p = d.find(bytes([lo, hi]), p + 1)
        if p < 0:
            break
        if (p // 0x8000) == (h // 0x8000):
            continue
        refs2.append(p)
    print(f'    punteros 16-bit: {len(refs2)}')

print()
print('=' * 76)
print('2) RAMA DE CODIGO QUE USA LOS STRINGS DEL DEBUG MODE')
print('=' * 76)
# los strings del debug mode estan a $038920-$038D00 en banco 03
# buscar en el ROM el rango de punteros $8920-$8D00 referenciado
targets = set(range(0x8920, 0x8D00, 0x20))
found = {}
for i in range(0, len(d) - 1):
    v = d[i] | (d[i + 1] << 8)
    if v in targets and (i // 0x8000) != 3:
        found.setdefault(i // 0x8000, []).append((i, v))
for bnk in sorted(found):
    print(f'  banco {bnk:02X}: {len(found[bnk])} referencias a la zona de debug')
    for off, v in found[bnk][:14]:
        # desensamblar alrededor
        ini = off - 6
        m, x = 1, 1
        print(f'      @{r.offset_to_addr(off):06X} -> ${v:04X}')