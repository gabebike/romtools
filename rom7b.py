"""
rom7b.py - Busqueda de Mode 7 en la ROM, con TODOS los modos de direccionamiento.

rom7.py solo buscaba "STA $21xx" por direct page (85 xx 21) y no encontro nada.
Eso no demuestra que no haya Mode 7: solo demuestra que el juego no usa DP=0.
Namco suele escribir los registros del PPU desde una tabla con "STA $2100,Y"
(99 00 21) y recorrerla con un contador, o con indexed indirect.

Aqui se buscan TODAS las formas de tocar un registro $21xx:
    85 xx 21   STA dp          86 xx 21   STX dp
    99 xx 21   STA abs,Y       B9 xx 21   LDA abs,Y
    9D xx 21   STA abs,X       BD xx 21   LDA abs,X
    8F xx 21 00 00  STA.l     8E xx 21 00 00  STX.l
    92 xx      STA (dp),y     93 xx      STA (dp),y
y ademas cualquier par 21 00-3F, que es un operando de registro del PPU.

De cada hallazgo se saca el CONTEXTO: los bytes de antes y despues, que es lo
que permite reconstruir la instruccion y seguir el flujo.
"""
from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

ROM = Path(r'M:\win\Smash Tennis (Europe).sfc')
LOROM = True                # la cabecera esta en 0x7FC0, luego es LoROM

OPS = {
    0x85: 'STA dp', 0x86: 'STX dp', 0x84: 'STY dp',
    0xA5: 'LDA dp', 0xA6: 'LDX dp', 0xA4: 'LDY dp',
    0x99: 'STA abs,Y', 0xB9: 'LDA abs,Y', 0xB4: 'LDY abs,Y',
    0x9D: 'STA abs,X', 0xBD: 'LDA abs,X',
    0xE5: 'INC dp', 0xC5: 'DEC dp', 0xC6: 'DEC dp',
    0xF5: 'INC dp,X',
}

REG = {
    0x00: 'PAL/BG', 0x01: 'OBPAL', 0x02: 'OBP0', 0x03: 'OBP1', 0x04: 'OBP2',
    0x05: 'BGMODE', 0x06: 'MOSAIC', 0x07: 'BG1SC', 0x08: 'BG2SC',
    0x0A: 'BG1NBA', 0x0B: 'BG2NBA',
    0x0C: 'BG1DTA', 0x0D: 'BG2DTA', 0x0E: 'BG1DTB', 0x0F: 'BG2DTB',
    0x10: 'BG1HOFS', 0x11: 'BG1VOFS', 0x12: 'BG2HOFS', 0x13: 'BG2VOFS',
    0x15: 'BG3HOFS', 0x16: 'BG3VOFS', 0x18: 'BG4HOFS', 0x19: 'BG4VOFS',
    0x1A: 'BG3DTA', 0x1B: 'M00/M10', 0x1C: 'M01', 0x1D: 'M10',
    0x1E: 'M11', 0x1F: 'SETAFFINE', 0x20: 'NEXTOBJ', 0x21: 'OAMADDL',
    0x23: 'CGSEL', 0x24: 'BGSEL',
    0x28: 'M31', 0x29: 'M32',
    0x2B: 'CH1AM', 0x2C: 'CH2AM', 0x2D: 'CH3AM', 0x2E: 'CH4AM',
    0x30: 'CGWS', 0x31: 'CGADS', 0x32: 'PREG0', 0x33: 'PREG1',
    0x3C: 'TMW', 0x3D: 'TSW', 0x3E: 'TEW', 0x3F: 'TFC',
}
NOMBRE7 = ('BGMODE(b3)', 'M00', 'M01', 'M10', 'M11', 'SETAFFINE', 'M31', 'M32')


def a_rom(off):
    if LOROM:
        return ((off & 0x7FFF) * 2) + ((off >> 14) & 3) * 0x8000
    return 0xC00000 + off * 2


def todos_los_registros(d):
    """Todos los sitios donde un operando $21xx aparece."""
    hits = []
    i = 0
    n = len(d)
    while i < n - 2:
        b = d[i]
        if b in OPS and d[i + 2] == 0x21 and d[i + 1] <= 0x3F:
            hits.append((i, b, d[i + 1], 3))
            i += 3
            continue
        # STA.l / STX.l
        if b in (0x8F, 0x8E) and d[i + 3] == 0x21 and d[i + 4] == 0x00 \
                and d[i + 2] <= 0x3F:
            hits.append((i, b, d[i + 2], 5))
            i += 5
            continue
        i += 1
    return hits


def main():
    d = ROM.read_bytes()
    print('=' * 74)
    print('ACCESOS A REGISTROS DEL PPU ($2100-$213F)')
    print('=' * 74)
    print()
    hits = todos_los_registros(d)
    print(f'  {len(hits)} accesos')
    print()

    por_reg = defaultdict(list)
    for pos, op, reg, largo in hits:
        por_reg[reg].append((pos, op))

    print(f'  {"reg":>6} {"nombre":<12}{"n":>5}')
    for reg in sorted(por_reg):
        nom = REG.get(reg, '?')
        marca = ''
        if reg == 0x05:
            marca = '  <-- Mode 7 si vale 0x08'
        if reg in (0x1B, 0x1C, 0x1D, 0x1E, 0x28, 0x29):
            marca = '  <-- matriz / centro de Mode 7'
        if reg == 0x1F:
            marca = '  <-- SETAFFINE'
        print(f'  ${reg:04X}  {nom:<12}{len(por_reg[reg]):>5}{marca}')

    print()
    print('=' * 74)
    print('LOS SITIOS DE BGMODE ($2105): QUE VALOR SE ESCRIBE')
    print('=' * 74)
    print()
    for pos, op in por_reg.get(0x05, []):
        ctx = d[max(0, pos - 14):pos + 10]
        # buscar el operando inmediato mas cercano por delante
        val = None
        for back in range(1, 13):
            p = pos - back
            if p < 0:
                break
            if d[p] == 0xA9:          # LDA #nn
                val = d[p + 1]
                break
        if val is None:
            # a veces es un bloque: SEC/LDA #$0008 ; STA $2105 -> bytes 8F 08 21
            val = -1
        m7 = ''
        if val is not None and val >= 0 and val & 0x08:
            m7 = '   <<<< MODO 7 ACTIVADO'
        print(f'  ROM ${a_rom(pos):06X}  {OPS[op]:<11}  valor {val}'
              f'{"" if val < 0 else " 0x%02X" % val}{m7}')
        print(f'      {ctx.hex(" ")}')
    print()

    print('=' * 74)
    print('LOS SITIOS DE LA MATRIZ Y EL CENTRO (lo que hace el panorama)')
    print('=' * 74)
    print()
    for reg in (0x1B, 0x1C, 0x1D, 0x1E, 0x28, 0x29):
        if not por_reg.get(reg):
            continue
        print(f'  ${reg:04X}  {REG[reg]}  ({len(por_reg[reg])} sitios)')
        for pos, op in por_reg[reg][:10]:
            ctx = d[max(0, pos - 16):pos + 12]
            print(f'      ROM ${a_rom(pos):06X}  {OPS[op]:<11} {ctx.hex(" ")}')
        print()

    print('=' * 74)
    print('BUSQUEDA DE LA CONSTANTE DE MODE 7 (0x08 en $2105)')
    print('=' * 74)
    print()
    print('  "LDA #$08 ; STA $2105" son los bytes  A9 08 ... 85 05 21')
    print()
    for pos, op, reg, largo in hits:
        if reg != 0x05:
            continue
        for back in (1, 2, 3, 4, 5, 6, 7, 8):
            p = pos - back
            if p >= 0 and d[p] == 0xA9 and d[p + 1] == 0x08:
                ctx = d[max(0, pos - 10):pos + 6]
                print(f'  ROM ${a_rom(pos):06X}   {ctx.hex(" ")}')
                break
    print()
    print('  Y la forma larga "LDA #$0008 ; STA.l $2105":')
    for pos, op, reg, largo in hits:
        if reg != 0x05 or largo != 5:
            continue
        for back in range(2, 16):
            p = pos - back
            if p >= 0 and d[p] == 0xA9 and d[p + 1] == 0x08:
                ctx = d[max(0, pos - 12):pos + 10]
                print(f'  ROM ${a_rom(pos):06X}   {ctx.hex(" ")}')
                break


if __name__ == '__main__':
    main()
