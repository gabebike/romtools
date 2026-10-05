"""f2_strings.py - Barrido de strings del ROM.

Objetivo: descubrir el esquema de almacenamiento de texto y localizar
  - los strings del arbitro (IN!/OUT/FAULT/LINE IN/...)
  - los 20 nombres de personaje
  - los nombres de los golpes
"""
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom  # noqa: E402

ROM = r"M:\win\Smash Tennis (Europe).sfc"
r = SNESRom(ROM)
d = r.data


def addr(off: int) -> str:
    return f"{r.offset_to_addr(off):06X}"


# ----------------------------------------------------------------------
# 1. Strings ASCII (>=4 chars imprimibles)
# ----------------------------------------------------------------------
print("=" * 78)
print("1) STRINGS ASCII  (>= 4 caracteres)")
print("=" * 78)
pat = re.compile(rb'[\x20-\x7E]{4,}')
found: list[tuple[int, str]] = [(m.start(), m.group().decode('latin-1'))
                                for m in pat.finditer(d)]
print(f"Total: {len(found)} cadenas\n")
for off, s in found:
    bank = off // 0x8000
    print(f"  ${addr(off):>6}  bank {bank:02X}  |{s}|")

# ----------------------------------------------------------------------
# 2. Cadenas de 3 letras followed by null/padding -> posibles nombres
# ----------------------------------------------------------------------
print()
print("=" * 78)
print("2) POSIBLES NOMBRES DE PERSONAJE (3-8 letras, en banco de datos)")
print("=" * 78)
NAME = re.compile(rb'\x00([A-Z]{3,8})\x00')
names: dict[str, list[int]] = {}
for m in NAME.finditer(d):
    s = m.group(1).decode()
    names.setdefault(s, []).append(m.start() + 1)
for s, offs in sorted(names.items()):
    banks = sorted({o // 0x8000 for o in offs})
    print(f"  {s:<10} x{len(offs):<3} bancos {[f'{b:02X}' for b in banks]}"
          f"  primeras: {[f'${addr(o):>6}' for o in offs[:6]]}")

# ----------------------------------------------------------------------
# 3. Tablas de punteros: buscar dirs LoROM hacia bancos de texto
# ----------------------------------------------------------------------
print()
print("=" * 78)
print("3) POSIBLES TABLAS DE CADENAS (punteros consecutivos a banco alto)")
print("=" * 78)
# En un banco de codigo, una tabla de punteros 16-bit apunta a $XX:yyyy
# con XX = banco de datos (0x10-0x1F tipicamente) y el puntero aumenta.
for bank in range(0, 16):
    base = bank * 0x8000
    i = 0
    while i < 0x8000 - 8:
        v = int.from_bytes(d[base + i:base + i + 2], 'little')
        nxt = int.from_bytes(d[base + i + 2:base + i + 4], 'little')
        if 0x8000 <= v < 0xFFFF and nxt == v + 1 and v & 0xFF != 0xFF:
            run, cur = 2, v
            while (int.from_bytes(d[base + i + run * 2:base + i + run * 2 + 2], 'little')
                   == cur + run):
                run += 1
                cur += 1
            if run >= 6:
                tgt_bank = v >> 8
                seg = []
                for k in range(min(run, 24)):
                    p = int.from_bytes(d[base + i + k * 2:base + i + k * 2 + 2], 'little')
                    tgt = p * 0x8000 + (p & 0x7FFF)
                    t = d[tgt:tgt + 14]
                    seg.append(t.split(b'\x00')[0].decode('latin-1'))
                print(f"  code bank {bank:02X} ${addr(base+i)}: {run} punteros -> "
                      f"bank {tgt_bank:02X}")
                print(f"      -> {seg}")
                i += run * 2
                continue
        i += 2
