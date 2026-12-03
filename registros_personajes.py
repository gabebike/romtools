"""registros_personajes.py - Vuelca los 26 REGISTROS POR PERSONAJE y sus campos.

Cadena confirmada ($01:A0D8..):
    char  = $1070,Y            (indice de personaje)
    V     = WRAM[$0110 + 2*char]
    P     = ROM[$01:8000 + 2*V]   puntero de 16 bits
    26 punteros V=0..25 -> $806B + n*$37   (registros de 55 bytes)

Campos vistos hasta ahora:
    P+$0D  byte (AND #$00FF)
    P+$17/$1B/$1F/$23  -> SENSYU (4 golpes x 4 bytes)  [jump 0..3]
    P+$2B/$2C/$2D      -> x4 = desplazamiento de familia [jump 8..19]
    P+$0F              -> jump 32

Salida: registros crudos, campos que VARÍAN entre personajes, y el
consumidor $B35F (lee los 4 bytes de parametros).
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


# --- 1) consumidor de la direccion de parametros ---------------------------
disasm(0x01B35F, 40, "1) $01:B35F - lee los 4 bytes de parametros (A = dir)")

# --- 2) el resto de la rutina de inicializacion del personaje -------------
disasm(0x01A0EF, 46, "2) $01:A0EF.. - mas campos leidos del registro P")

# --- 3) los 26 registros --------------------------------------------------
print()
print("=" * 84)
print("3) LOS 26 REGISTROS ($806B + n*$37, 55 bytes)")
print("=" * 84)
PUNTS = []
o8000 = off(0x018000)
for v in range(26):
    P = d[o8000 + 2 * v] | (d[o8000 + 2 * v + 1] << 8)
    PUNTS.append(P)
print("  punteros:", ' '.join(f"${p:04X}" for p in PUNTS))
diffs = [PUNTS[i + 1] - PUNTS[i] for i in range(len(PUNTS) - 1)]
print("  pasos   :", diffs)

REG = []
for v, P in enumerate(PUNTS):
    o = off(0x010000 + P) if False else None
    # P esta en bank 01 ($01:P) -> file = 0x8000 + (P & 0x7FFF)
    fo = 0x8000 + (P & 0x7FFF)
    bytes_ = list(d[fo:fo + 55])
    REG.append(bytes_)

print()
print(f"  {'V':>3} {'P':>6}  " + ''.join(f"{k:02X} " for k in range(0, 55, 4)) + " ...")
for v, P in enumerate(PUNTS):
    b = REG[v]
    row = ''.join(f"{b[k]:02X} " for k in range(0, 55, 4))
    print(f"  {v:>3} ${P:04X}  {row}")

# --- 4) campos que varian --------------------------------------------------
print()
print("=" * 84)
print("4) CAMPOS QUE VARIAN ENTRE PERSONAJES (byte a byte)")
print("=" * 84)
print(f"  {'off':>5}  {'distintos':>9}  valores (V=0..25)")
for k in range(55):
    vals = [REG[v][k] for v in range(26)]
    if len(set(vals)) > 1:
        print(f"  ${k:02X}    {len(set(vals)):>3}      "
              + ' '.join(f"{x:02X}" for x in vals))

# --- 5) SENSYU por personaje (P+$17, +$1B, +$1F, +$23) --------------------
print()
print("=" * 84)
print("5) SENSYS/DRIVE ESPECIAL POR PERSONAJE (P+$17/$1B/$1F/$23) = 4 bytes c/u")
print("=" * 84)
print(f"  {'V':>3} {'P':>6}   FORE-A       FORE-B       BACK-A       BACK-B")
for v, P in enumerate(PUNTS):
    b = REG[v]
    cells = []
    for base in (0x17, 0x1B, 0x1F, 0x23):
        cells.append(' '.join(f"{b[base + i]:02X}" for i in range(4)))
    print(f"  {v:>3} ${P:04X}   " + '  '.join(cells))

# --- 6) offsets de familia (P+$2B..) y direcciones alcanzables -------------
print()
print("=" * 84)
print("6) OFFSETS DE FAMILIA (x4) y direcciones alcanzables en $8601..$86B0")
print("=" * 84)
BASES = [0x8601, 0x8605, 0x8609, 0x860D,      # jump 4..7 (fijo)
         0x8611, 0x8621,                       # jump 9/11 bajo
         0x8631, 0x8645,                       # jump 8/10/9/11
         0x8659, 0x865D, 0x8661, 0x8671,       # jump 24..29
         0x8681, 0x8691, 0x86A1]               # jump 30/31/33
print(f"  {'V':>3} " + ' '.join(f"${b:04X}" for b in BASES))
offs_por_campo = {}
for k in (0x2B, 0x2C, 0x2D, 0x2E, 0x2F, 0x30, 0x31, 0x32, 0x33, 0x34,
          0x35, 0x36):
    vals = set(REG[v][k] for v in range(26))
    if vals:
        offs_por_campo[k] = vals
print("  campos $2B..$36 con valores:", {f"${k:02X}": sorted(s)
                                        for k, s in offs_por_campo.items()})
for v in range(26):
    b = REG[v]
    row = []
    for base in BASES:
        # usamos el campo que toque: ver disasm; probamos $2B/$2C/$2D
        row.append(f"{base:04X}")
    # solo mostramos los offsets crudos
    print(f"  {v:>3} " + ' '.join(f"{b[k]:02X}" for k in
                                  (0x2B, 0x2C, 0x2D, 0x2E, 0x2F, 0x30)))

# --- 7) todos los slots de $8601..$86B0 con etiqueta de alcanzabilidad ----
print()
print("=" * 84)
print("7) SLOTS $8601..$86B0 (44) - valores y si son alcanzables")
print("=" * 84)
o = off(0x018601)
print(f"  {'slot':>4} {'addr':>7} {'bytes':<14} {'(dec)':<18} nota")
for k in range(44):
    a = 0x8601 + 4 * k
    b = list(d[o + 4 * k:o + 4 * k + 4])
    dec = ','.join(f"{x:3d}" for x in b)
    if all(x == 0 for x in b):
        nota = '(vacio)'
    else:
        nota = ''
    print(f"  {k:>4} ${a:04X}   {' '.join(f'{x:02X}' for x in b):<14} "
          f"{dec:<18} {nota}")
