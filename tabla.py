"""
tabla.py - Volcar los 32 bytes de cada entrada de la tabla de golpes
($018DB5, bank 01, 24 entradas) e interpretarlos de varias formas.

El objetivo es deducir la semántica de cada campo. La vía es empírica:
comparar las 24 entradas entre sí. Los golpes mas fuertes (SMASH) y los
mas flojos (SENSYU) tienen que diferir en el campo que sea la velocidad.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom  # noqa: E402

rom = SNESRom(r"M:\win\Smash Tennis (Europe).sfc")

BASE = 0x018DB5
paso = 0x20
N = 24

FAMILIAS = ['SENSYU', 'SENSYU', 'SENSYU', 'SENSYU',
            'KYOUTUU', 'KYOUTUU', 'KYOUTUU', 'KYOUTUU',
            'VOLLEY(L)', 'VOLLEY(L)', 'VOLLEY(L)', 'VOLLEY(L)',
            'L-VOLLEY', 'L-VOLLEY', 'L-VOLLEY', 'L-VOLLEY',
            'H-VOLLEY', 'H-VOLLEY', 'H-VOLLEY', 'H-VOLLEY',
            'SMASH', 'SMASH', 'SERVICE', 'SERVICE']
LADOS = ['FORE-A', 'FORE-B', 'BACK-A', 'BACK-B']


def s8(v):
    return v - 256 if v & 0x80 else v


def f88(v):
    """8.8 fijo -> float"""
    return v / 256.0


def leer_entrada(i):
    a = BASE + i * paso
    return a, rom.peek(a, paso)


print("=" * 100)
print("TABLA DE GOLPES: 24 entradas x 32 bytes en $018DB5 (bank 01)")
print("=" * 100)

entradas = []
for i in range(N):
    a, b = leer_entrada(i)
    entradas.append(b)

# ---------------------------------------------------------------- hexdump
print()
print("--- HEXDUMP (16 bytes por linea, $00-$0F y $10-$1F) ---")
print(f"{'#':>3} {'dir':>7} {'familia':<10} {'variante':<8}  "
      f"{'00-0F':<48} {'10-1F':<48}")
for i in range(N):
    a, b = entradas and (BASE + i * paso, entradas[i]) or (0, b'')
    fam = FAMILIAS[i]
    var = LADOS[i % 4] if i < 20 else ('A' if i % 2 == 0 else 'B')
    h0 = ' '.join(f'{x:02X}' for x in b[0:16])
    h1 = ' '.join(f'{x:02X}' for x in b[16:32])
    print(f"{i:3d} ${a:06X} {fam:<10} {var:<8}  {h0:<48} {h1:<48}")

# ---------------------------------------------------------------- words
print()
print("--- como 16 palabras de 16 bits (LE) ---")
print(f"{'#':>3} {'dir':>7}  " + ' '.join(f'{w:>6}' for w in range(16)))
for i in range(N):
    a = BASE + i * paso
    b = entradas[i]
    ws = [int.from_bytes(b[j:j + 2], 'little') for j in range(0, 32, 2)]
    print(f"{i:3d} ${a:06X}  " + ' '.join(f'{v:6d}' for v in ws))

# ---------------------------------------------------------------- signed bytes
print()
print("--- como 32 bytes con signo (-128..127) ---")
print(f"{'#':>3}  " + ' '.join(f'{k:>4}' for k in range(32)))
for i in range(N):
    b = entradas[i]
    print(f"{i:3d}  " + ' '.join(f'{s8(x):4d}' for x in b))

# ---------------------------------------------------------------- 8.8 fijo
print()
print("--- como 16 valores 8.8 fijos (v/256) ---")
print(f"{'#':>3}  " + ' '.join(f'{w:>6}' for w in range(16)))
for i in range(N):
    b = entradas[i]
    ws = [f88(int.from_bytes(b[j:j + 2], 'little')) for j in range(0, 32, 2)]
    print(f"{i:3d}  " + ' '.join(f'{v:6.2f}' for v in ws))

# ---------------------------------------------------------------- variacion
print()
print("--- que byte VARIA entre golpes de la misma familia ---")
for base_fam, nombre in ((0, 'SENSYU'), (4, 'KYOUTUU'), (8, 'VOLLEY(L)'),
                         (12, 'L-VOLLEY'), (16, 'H-VOLLEY')):
    grupo = entradas[base_fam:base_fam + 4]
    vars_ = [k for k in range(32) if len({g[k] for g in grupo}) > 1]
    const = [k for k in range(32) if len({g[k] for g in grupo}) == 1]
    print(f"  {nombre:<10} variables: {vars_}")
    print(f"  {'':<10} constantes: {const}  = "
          + ' '.join(f'{grupo[0][k]:02X}' for k in const))

print()
print("--- que byte varia entre las 4 variantes de cada golpe (A/B x L/R) ---")
for i in range(0, 24, 2):
    a, b = entradas[i], entradas[i + 1]
    diff = [k for k in range(32) if a[k] != b[k]]
    print(f"  #{i:2d} vs #{i+1:2d}: difieren en {diff}   "
          + ' '.join(f'{a[k]:02X}/{b[k]:02X}' for k in diff))
