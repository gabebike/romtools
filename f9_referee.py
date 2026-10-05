"""f9_referee.py - Localiza y decodifica la tabla de llamadas del arbitro
y busca los nombres de los 20 personajes.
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
print("=" * 88)
print("A) LOCALIZACION DE LA TABLA DEL ARBITRO (ancla: 'LU  SERVICE ZONE')")
print("=" * 88)
anchors = [b'LU  SERVICE ZONE', b'SINGLES IN   D', b'DOUBLES IN   U',
           b'MIZU TAMARI', b'HITO DAKE KABE', b'FALL (PRI 2)',
           b'BOUND A', b'LINE   I N', b'LINE   O U T']
for a in anchors:
    pos, hits = -1, []
    while True:
        pos = d.find(a, pos + 1)
        if pos < 0:
            break
        hits.append(pos)
    print(f"  {a.decode():<20} -> {[f'{addr(h)} (file {h:#08x}, bank {h//0x8000:02X})' for h in hits]}")

# ----------------------------------------------------------------------
print()
print("=" * 88)
print("B) DECODIFICACION: la region del arbitro es 1 byte/caracter")
print("=" * 88)
base = d.find(b'LU  SERVICE ZONE')
if base < 0:
    print("  no encontrada")
else:
    start = base - 2                       # precede a '(LU'
    # Los nombres de 4 zonas empiezan por '(' ; el resto son los mensajes.
    print(f"  inicio de region: {addr(start)}  (file {start:#08x})")
    print(f"  bytes crudos: {d[start:start+48].hex(' ')}")
    print()
    # Volcado legible, 64 bytes por linea
    for i in range(0, 0x400, 64):
        off = start + i
        if off + 64 > len(d):
            break
        chunk = d[off:off + 64]
        if all(b == 0xFF for b in chunk):
            print("  ---- fin (FF) ----")
            break
        asc = ''.join(chr(b) if 0x20 <= b < 0x7F else '.' for b in chunk)
        print(f"  {addr(off)}  {asc}")

# ----------------------------------------------------------------------
print()
print("=" * 88)
print("C) ESTRUCTURA: separadores y entradas de 32 bytes desde el inicio")
print("=" * 88)
if base >= 0:
    start = base - 2
    for i in range(0, 30):
        off = start + i * 32
        if off + 32 > len(d):
            break
        if d[off] == 0xFF:
            print(f"  {i:2d} {addr(off)}  <fin: FF FF>")
            break
        asc = ''.join(chr(b) if 0x20 <= b < 0x7F else '.' for b in d[off:off + 32])
        print(f"  {i:2d} {addr(off)}  |{asc}|")

# ----------------------------------------------------------------------
print()
print("=" * 88)
print("D) BUSQUEDA DE NOMBRES DE PERSONAJE: texto 1-byte, mayusculas, 3-9")
print("=" * 88)
NAMEPAT = re.compile(rb'(?<![A-Z])[A-Z][A-Z\-\.]{2,8}(?![A-Z])')
cands: dict[str, list[int]] = {}
for m in NAMEPAT.finditer(d):
    s = m.group().decode()
    if len(s) >= 3:
        cands.setdefault(s, []).append(m.start())
# filtrar: parece nombre propio -> no esta dentro de un string largo conocido
print(f"  {len(cands)} secuencias candidatas. Las que aparecen 1 vez y son de 3-8 letras:")
shown = 0
for s, offs in sorted(cands.items(), key=lambda kv: kv[1][0]):
    if len(offs) == 1 and 3 <= len(s) <= 8 and s.isalpha():
        o = offs[0]
        print(f"    {addr(o)}  bank {o//0x8000:02X}  {s}")
        shown += 1
        if shown > 70:
            break
