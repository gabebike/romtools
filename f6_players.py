"""f6_players.py - Localizador de la tabla de 20 personajes.

Pista: el editor declara campos NAME / No. / SEX / ARM / HEAD / SWING /
COLOR / FORE-BACK / LARGE-SMALL. Con 20 personajes, buscamos una tabla de
20 registros de paso constante donde el campo NAME sea texto en glifos de
2 bytes y el resto sean bytes pequenos (0x00-0x0F).
"""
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


def name_score(off: int, gl: int) -> tuple[bool, str]:
    """Es un nombre? n glifos legibles seguidos de relleno."""
    if any(not (0x20 <= d[off + k * 2] < 0x7F) for k in range(gl)):
        return False, ''
    if any(d[off + k * 2 + 1] != 0x20 for k in range(gl)):
        return False, ''
    s = ''
    for k in range(gl):
        c = d[off + k * 2]
        s += ' ' if c == 0x20 else chr(c)
    s = s.rstrip()
    if not (2 <= len(s) <= gl):
        return False, s
    if not all(c.isalpha() or c in ' .-_&' for c in s):
        return False, s
    return True, s


print("=" * 86)
print("A) ESTRUCTURAS DE 20 REGISTROS CON NOMBRE EN GLIFOS (paso 16..80)")
print("=" * 86)

hits = []
for stride in range(16, 84, 2):
    for base in range(0, len(d) - 20 * stride, 2):
        names, ok = [], True
        for i in range(20):
            good, s = name_score(base + i * stride, min(stride // 2, 16))
            if not good:
                ok = False
                break
            names.append(s)
        if not ok or len(set(names)) < 12:
            continue
        # los bytes tras el nombre deben ser pequenos y similares entre registros
        tail_bad = 0
        for i in range(20):
            for k in range(stride // 2, stride):
                if d[base + i * stride + k] > 0x20:
                    tail_bad += 1
        if tail_bad > 40:
            continue
        hits.append((base, stride, names, tail_bad))

for base, stride, names, tb in hits:
    print()
    print(f"  *** base {addr(base)} (file {base:#08x}, bank {base//0x8000:02X})"
          f"  paso {stride}  cola-no-pequena {tb}")
    for i, n in enumerate(names):
        print(f"        {i:2d}  {n}")

if not hits:
    print("  (ninguna con 20 registros)")
    print()
    print("  Reintento mas laxo: 8..24 registros, paso par, nombre >= 2 glifos")
    for stride in range(16, 84, 2):
        for base in range(0, len(d) - 20 * stride, 2):
            names = []
            for i in range(20):
                good, s = name_score(base + i * stride, min(stride // 2, 16))
                if not good:
                    break
                names.append(s)
            if len(names) >= 10 and len(set(names)) >= 8:
                print(f"    base {addr(base)}  paso {stride}  {len(names)} nombres:"
                      f" {names[:20]}")
                break
        else:
            continue
        break

print()
print("=" * 86)
print("B) ETIQUETAS DE CAMPO CONFIRMADAS (bank 02, $008616)")
print("=" * 86)
base = 0x0616
for i in range(0, 12):
    off = base + i * 32
    chars = ''.join(chr(d[off + k * 2]) if d[off + k * 2] != 0x20 else ' '
                    for k in range(16)).rstrip()
    if any(0x20 < d[off + k * 2] < 0x7F for k in range(16)):
        print(f"  {addr(off)}  |{chars:<16}|")

print()
print("=" * 86)
print("C) RODEO DEL EDITOR DE DATOS (bank 02, $008800-$008C00)")
print("=" * 86)
# Volcado en bruto de la zona del editor para ver la estructura de columnas
for off in range(0x0D00, 0x0F00, 32):
    chars = ''.join(chr(d[off + k * 2]) if 0x20 <= d[off + k * 2] < 0x7F else '.'
                    for k in range(16))
    print(f"  {addr(off)}  {d[off:off+32].hex(' ')}")
    print(f"           |{chars}|")
