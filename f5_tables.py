"""f5_tables.py - Localizador automatico de tablas de texto de 16 glifos.

Formato confirmado: cada entrada = 16 glifos x 2 bytes = 32 bytes.
Cada glifo = [ascii imprimible][0x20 o 0x40].
"""
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom  # noqa: E402

ROM = r"M:\win\Smash Tennis (Europe).sfc"
r = SNESRom(ROM)
d = r.data
BLANK = (0x20, 0x40)
ENTRY = 32          # 16 glifos


def entry_ok(off: int) -> bool:
    for k in range(16):
        lo = d[off + k * 2]
        hi = d[off + k * 2 + 1]
        if not (0x20 <= lo < 0x7F):
            return False
        if hi not in BLANK and hi != 0x00:
            return False
    return True


def text(off: int) -> str:
    return ''.join(' ' if d[off + k * 2] in BLANK else chr(d[off + k * 2])
                   for k in range(16)).rstrip()


def addr(off: int) -> str:
    return f"{r.offset_to_addr(off):06X}"


def nonempty(off: int) -> bool:
    return any(d[off + k * 2] not in BLANK for k in range(16))


# ----------------------------------------------------------------------
print("=" * 84)
print("TODAS LAS TABLAS DE 16 GLIFOS CON >= 2 ENTRADAS NO VACIAS")
print("=" * 84)

tables = []
off = 0
n = len(d)
while off <= n - ENTRY:
    if entry_ok(off) and nonempty(off):
        start = off
        rows = []
        while off <= n - ENTRY and entry_ok(off):
            rows.append((off, text(off)))
            off += ENTRY
        if len(rows) >= 2:
            tables.append((start, rows))
    else:
        off += ENTRY if (off % ENTRY == 0) else 1
        off = off - (off % ENTRY) if False else off

for start, rows in tables:
    filled = [t for _, t in rows if t]
    print()
    print(f"--- base {addr(start)}  (file {start:#08x}, bank {start//0x8000:02X})"
          f"  {len(rows)} entradas ---")
    for i, (o, t) in enumerate(rows):
        mark = '' if t else '   (vacia)'
        print(f"   {i:3d}  {addr(o)}  |{t:<16}|{mark}")

print()
print("=" * 84)
print(f"RESUMEN: {len(tables)} tablas")
print("=" * 84)
for start, rows in tables:
    filled = [t for _, t in rows if t]
    print(f"  {addr(start)}  bank {start//0x8000:02X}  "
          f"{len(rows):3d} filas ({len(filled)} con texto)  "
          f"| {filled[0] if filled else '-'}")
