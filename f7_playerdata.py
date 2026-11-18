"""f7_playerdata.py - Tabla de 20 jugadores por firma binaria.

Pista del editor: cada registro se muestra como  <etiqueta> <6 valores 0-0F>
   A 0 0 0 0 0 0
   (S 0 0 0 0 0 0
   , 4 4
   (F 0 0 0 0 0 0
   (B 0 0 0 0 0 0
Buscamos 20 registros de paso constante con esa estructura.
"""
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom  # noqa: E402

ROM = r"R:\win\Smash Tennis (Europe).sfc"
r = SNESRom(ROM)
d = r.data


def addr(off: int) -> str:
    return f"{r.offset_to_addr(off):06X}"


def bank_off(bank: int, snes_addr: int) -> int:
    """Direccion SNES en un banco concreto -> offset de fichero."""
    return bank * 0x8000 + ((snes_addr & 0xFFFF) - 0x8000)


print("=" * 88)
print("A) REGLAS DE PISTA EN EL EDITOR (bank 02, $0085xx-$0092xx)")
print("=" * 88)
b2 = 0x10000
for a in range(0x8500, 0x8600, 16):
    off = b2 + (a - 0x8000)
    txt = ''.join(chr(d[off + k]) if 0x20 <= d[off + k] < 0x7F else '.'
                  for k in range(16))
    print(f"  {addr(off)}  {d[off:off+16].hex(' ')}  |{txt}|")

print()
print("=" * 88)
print("B) ETIQUETAS FEMALE/MALE/RIGHT/LEFT (bank 02, $008616)")
print("=" * 88)
off = bank_off(0x02, 0x8616)
for i in range(10):
    o = off + i * 32
    chars = ''.join(chr(d[o + k * 2]) if 0x20 <= d[o + k * 2] < 0x7F else '.'
                    for k in range(16))
    print(f"  {addr(o)}  |{chars:<16}|")

print()
print("=" * 88)
print("C) CABECERA DEL EDITOR (bank 02, $008D52-$0093xx) decodificada")
print("=" * 88)
off = bank_off(0x02, 0x8D52)
for i in range(0, 34):
    o = off + i * 32
    chars = ''.join(chr(d[o + k * 2]) if 0x20 <= d[o + k * 2] < 0x7F else '.'
                    for k in range(16))
    print(f"  {addr(o)}  |{chars:<16}|  {d[o:o+8].hex(' ')}")

print()
print("=" * 88)
print("D) BUSQUEDA DE TABLA DE 20 REGISTROS CON 6 VALORES 0-0F")
print("=" * 88)
found = 0
for stride in range(4, 48):
    for base in range(0, len(d) - 20 * stride):
        # cada registro: 6 bytes en 0..0x0F, y opcionalmente 1 byte de etiqueta
        ok = 0
        for i in range(20):
            rec = base + i * stride
            vals = [d[rec + k] for k in range(6)]
            if all(v <= 0x0F for v in vals):
                ok += 1
            else:
                break
        if ok < 16:
            continue
        # los valores no deben ser todos identicos (si no, es relleno)
        distinct = len({tuple(d[base + i * stride:base + i * stride + 6])
                        for i in range(20)})
        if distinct < 6:
            continue
        found += 1
        if found > 25:
            break
        print()
        print(f"  *** base {addr(base)} (file {base:#08x}, bank {base//0x8000:02X})"
              f"  paso {stride}  {ok} registros, {distinct} combinaciones")
        for i in range(20):
            rec = base + i * stride
            row = ' '.join(f'{d[rec+k]:02X}' for k in range(stride))
            print(f"      {i:2d}  {addr(rec)}  {row}")
    if found > 25:
        break

if not found:
    print("  (sin coincidencias)")
