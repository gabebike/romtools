"""nombres_tiles.py - Vuelca P+$00..$07 (nombre en tiles) para V 0..25 e
intentar mapear tile -> letra con la fuente del juego.
Busca la tabla de fuente: en $02 o $00 debe haber un mapa tile->ASCII o el
orden de los tiles es lineal (tile $00='A'?).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom          # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

print("NOMBRES P+$00..$07 por V (hex + intento ASCII tile=$20+):")
for v in range(26):
    P = 0x806B + v * 0x37
    off = 0x8000 + (P & 0x7FFF)
    raw = d[off:off + 8]
    asc = "".join(chr(b) if 0x20 <= b < 0x7F else "." for b in raw)
    asc2 = "".join(chr(0x41 + b) if b < 0x1A else "." for b in raw)
    print(f"  V{v:02d} P=${P:04X}: {raw.hex(' ')}  ascii20={asc!r}  A+={asc2!r}")

# Buscar la tabla de tiles de texto del HUD: patrón de letras en bank 02/00
print()
print("Busqueda de secuencia 'ABCDEFG' como tiles 00..05 o 01..06 en la ROM:")
for start in range(0, 7):
    pat = bytes(range(start, start + 7))
    # demasiado generico; buscar 'A'=0x00 seguido de 01.. en zonas de datos de texto
    pass

# Mejor: localizar donde se escribe el nombre en VRAM/OAM - leer $0118 (perfil)
print("Tabla $0118 (26 words) - indice de perfil por V:")
o = 0x8118
for v in range(26):
    lo, hi = d[o + 2 * v], d[o + 2 * v + 1]
    print(f"  V{v:02d}: ${lo | (hi << 8):04X}", end="")
    if v % 4 == 3:
        print()
print()
