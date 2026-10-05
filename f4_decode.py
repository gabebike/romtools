"""f4_decode.py - Decodificador real de las tablas de texto y datos.

Descubierto en el ROM: cada glifo ocupa 2 bytes [ascii][relleno 0x20 o 0x40].
Los nombres de golpe ocupan 16 ranuras de glifo (32 bytes) por entrada.
"""
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom  # noqa: E402

ROM = r"M:\win\Smash Tennis (Europe).sfc"
r = SNESRom(ROM)
d = r.data

BLANK = (0x20, 0x00, 0x40)


def glyphs(off: int, n: int) -> str:
    """Decodifica n glifos de 2 bytes a partir del offset de fichero."""
    s = []
    for k in range(n):
        lo = d[off + k * 2]
        hi = d[off + k * 2 + 1]
        s.append(' ' if lo in BLANK else chr(lo))
    return ''.join(s).rstrip()


def A(off: int) -> str:
    return f"{r.offset_to_addr(off):06X}"


def is_glyph_run(off: int, n: int) -> bool:
    for k in range(n * 2):
        b = d[off + k]
        if not (0x20 <= b < 0x7F):
            return False
        if k % 2 == 0 and d[off + k + 1] not in BLANK:
            return False
    return True


def table(start: int, slots: int, entries: int, label: str, stride: int | None = None):
    """Volca una tabla de entradas de 'slots' glifos."""
    print(f"\n{'='*78}\n{label}\n{'='*78}")
    stride = stride or slots * 2
    for i in range(entries):
        off = start + i * stride
        if not is_glyph_run(off, slots):
            print(f"  {i:2d}  {A(off)}  <no es texto: {d[off:off+8].hex(' ')}>")
            continue
        print(f"  {i:2d}  {A(off)}  |{glyphs(off, slots):<16}|")


# ----------------------------------------------------------------------
# 1. ARBITRO
# ----------------------------------------------------------------------
print("#" * 78)
print("# 1) TABLA DEL ARBITRO - bank 00, base $00F9B5, ranura de 16 glifos")
print("#" * 78)
base = 0x00F9B5
print(f"\n  inicio {A(base)}  bytes crudos: {d[base:base+32].hex(' ')}\n")
for i in range(0, 26):
    off = base + i * 32
    if off + 32 > len(d):
        break
    if d[off] == 0xFF:
        print(f"  {i:2d}  {A(off)}  <fin de tabla: FF FF...>")
        break
    ok = is_glyph_run(off, 16)
    txt = glyphs(off, 16) if ok else d[off:off + 16].hex(' ')
    print(f"  {i:2d}  {A(off)}  |{txt:<16}|  {'ok' if ok else 'RAW'}")

# ----------------------------------------------------------------------
# 2. GOLPES
# ----------------------------------------------------------------------
print()
print("#" * 78)
print("# 2) NOMBRES DE GOLPE - bank 01, base $008DB5, 16 glifos/entrada")
print("#" * 78)
table(0x008DB5, 16, 26, "SHOT TABLE (bank 01, original)")
print()
table(0x008DB5, 16, 26, "SHOT TABLE (bank 02, copia de runtime -> WRAM $8E00)")

# ----------------------------------------------------------------------
# 3. PLAYER DATA EDITOR
# ----------------------------------------------------------------------
print()
print("#" * 78)
print("# 3) PLAYER DATA EDITOR v0.96 - bank 02, base $008D52")
print("#" * 78)
base = 0x008D52
for i in range(0, 40):
    off = base + i * 32
    ok = is_glyph_run(off, 16)
    if ok:
        print(f"  {A(off)}  |{glyphs(off, 16):<16}|")
    elif all(b == 0x20 or b == 0x40 for b in d[off:off + 32]):
        print(f"  {A(off)}  |{'':<16}|  (vacio)")

# ----------------------------------------------------------------------
# 4. DEBUG MODE
# ----------------------------------------------------------------------
print()
print("#" * 78)
print("# 4) DEBUG MODE - bank 03, base $0088A3")
print("#" * 78)
base = 0x0088A3
for i in range(0, 14):
    off = base + i * 32
    if is_glyph_run(off, 16):
        print(f"  {A(off)}  |{glyphs(off, 16):<16}|")

# ----------------------------------------------------------------------
# 5. VALORES DE CAMPO
# ----------------------------------------------------------------------
print()
print("#" * 78)
print("# 5) ETIQUETAS DE CAMPO - bank 02, base $008616")
print("#" * 78)
base = 0x008616
for i in range(0, 10):
    off = base + i * 32
    if is_glyph_run(off, 16):
        print(f"  {A(off)}  |{glyphs(off, 16):<16}|")

# ----------------------------------------------------------------------
# 6. BUSQUEDA DE LOS 20 NOMBRES DE PERSONAJE
# ----------------------------------------------------------------------
print()
print("#" * 78)
print("# 6) BUSQUEDA DE NOMBRES: runs de glifos cortos (3-10) no vacios")
print("#" * 78)
# Los nombres de personaje seran entradas cortas. Busquemos runs contiguos
# de glifos de 2 bytes, 可能mente en el banco 02 junto al editor.
for bank in (0x00, 0x01, 0x02, 0x03):
    lo = bank * 0x8000
    hi = lo + 0x8000
    i = lo
    runs = []
    while i < hi - 2:
        if 0x41 <= d[i] <= 0x5A and d[i + 1] == 0x20:      # A-Z mayuscula
            j, chars = i, []
            while j < hi - 1 and 0x41 <= d[j] <= 0x5A and d[j + 1] == 0x20:
                chars.append(chr(d[j]))
                j += 2
                if len(chars) > 12:
                    break
            if 3 <= len(chars) <= 10:
                runs.append((i, ''.join(chars)))
            i = j
        else:
            i += 1
    if runs:
        print(f"\n  --- bank {bank:02X}: {len(runs)} candidatos ---")
        for off, s in runs:
            print(f"    {A(off)}  {s}")
