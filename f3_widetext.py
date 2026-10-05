"""f3_widetext.py - Extractor de texto de 2 bytes/caracter + volcado de las
tablas de juego localizadas en el barrido.

Formato de texto del ROM: cada caracter = [byte ASCII][0x00].
Resultado confirmado por los juegos de texto Namco en el propio banco 00.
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


def A(off: int) -> str:
    return f"{r.offset_to_addr(off):06X}"


def wide_strings(minlen: int = 3):
    """Cadenas codificadas como pares [ascii][0x00], con relleno opcional."""
    out = []
    i = 0
    n = len(d)
    while i < n - 1:
        if 0x20 <= d[i] < 0x7F and d[i + 1] == 0x00:
            start = i
            chars = []
            while i < n - 1 and 0x20 <= d[i] < 0x7F and d[i + 1] == 0x00:
                chars.append(chr(d[i]))
                i += 2
            if len(chars) >= minlen:
                out.append((start, ''.join(chars)))
        else:
            i += 1
    return out


def dump_region(off: int, length: int, label: str, wide: bool = True):
    print("-" * 78)
    print(f"{label}   [{A(off)} .. {A(off + length - 1)}]")
    print("-" * 78)
    step = 2 if wide else 1
    for i in range(0, length, 16 * step):
        chunk = d[off + i:off + i + 16 * step]
        if not chunk:
            break
        if wide:
            chars = ''.join(chr(chunk[k]) if 0x20 <= chunk[k] < 0x7F else
                            ('.' if chunk[k + 1] == 0 else '?')
                            for k in range(0, len(chunk) - 1, 2))
        else:
            chars = ''.join(chr(b) if 0x20 <= b < 0x7F else '.' for b in chunk)
        hx = ' '.join(f'{b:02X}' for b in chunk)
        print(f"  {A(off+i)}  {chars:<16}  {hx}")
    print()


print("#" * 78)
print("# A) TABLA DEL ARBITRO  (encontrada en $00F9B5)")
print("#" * 78)
dump_region(0x00F9B5 - 0x8000, 0x400, "ARBITRO / OUT CALLS", wide=True)

print("#" * 78)
print("# B) NOMBRES DE GOLPE  (encontrados en $008DB5, bank 01)")
print("#" * 78)
dump_region(0x008DB5 - 0x8000 + 0x8000, 0x520, "SHOT NAMES", wide=True)

print("#" * 78)
print("# C) PLAYER DATA EDITOR  (bank 02, $008D52)")
print("#" * 78)
dump_region(0x008D52, 0x600, "PLAYER DATA EDITOR", wide=True)

print("#" * 78)
print("# D) DEBUG MODE  (bank 03, $0088A3)")
print("#" * 78)
dump_region(0x0088A3, 0x200, "DEBUG MODE", wide=True)

print("#" * 78)
print("# E) VALORES DE SEX / ARM / HEAD  (bank 02, $008616)")
print("#" * 78)
dump_region(0x008616, 0x80, "SEX/ARM/HEAD/FORE-BACK/LARGE-SMALL", wide=True)

print("#" * 78)
print("# F) CHARSET / FONT INDEX  (bank 00, $009241)")
print("#" * 78)
dump_region(0x009241, 0xD0, "CHARSET TABLE", wide=False)

print("#" * 78)
print("# G) TABLA DE ANIMACIONES?  (bank 02, $00864A)")
print("#" * 78)
dump_region(0x00864A, 0x60, "ANIM / STATE NAMES", wide=True)

print("#" * 78)
print("# H) TODAS LAS CADENAS DE 2 BYTES CON PALABRAS CLAVE")
print("#" * 78)
KEYS = re.compile(r'VOLLEY|SMASH|LOB|KYOUT|SERVICE|SENSYU|STROBO|FORE|BACK|'
                  r'MIZU|GORO|WALL|FALL|BOUND|LINE|IN!|OUT|NAME|PLAYER|'
                  r'BALL|COURT|TOURNAMENT|DEBUG|FAULT|LET|NET|HEAD|SWING|ARM|SEX',
                  re.I)
allw = wide_strings(3)
print(f"Total cadenas de 2 bytes: {len(allw)}\n")
for off, s in allw:
    if KEYS.search(s) and len(s) > 3:
        print(f"  bank {off//0x8000:02X}  {A(off)}  |{s}|")
