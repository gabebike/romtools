"""f1_probe.py - Determinacion empirica del mapeo del ROM.

No se fia de las tablas de documentacion: comprueba donde esta realmente
la cabecera, los vectores y el codigo de inicio.
"""
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom  # noqa: E402

ROM = r"R:\win\Smash Tennis (Europe).sfc"
r = SNESRom(ROM)
d = r.data


def hexdump(off: int, n: int) -> str:
    out = []
    for i in range(0, n, 16):
        chunk = d[off + i:off + i + 16]
        if not chunk:
            break
        hx = ' '.join(f'{b:02X}' for b in chunk)
        asc = ''.join(chr(b) if 0x20 <= b < 0x7F else '.' for b in chunk)
        out.append(f"  file {off+i:08X}  {hx:<47}  |{asc}|")
    return '\n'.join(out)


print("=" * 72)
print("A) CABECERA COMPLETA: $00:FFB0-$00:FFFF  (file 0x7FB0-0x7FFF)")
print("=" * 72)
print(hexdump(0x7FB0, 0x50))

print()
print("=" * 72)
print("B) VECTORES: la tabla empieza en $00:FFF0 (file 0x7FF0)")
print("=" * 72)
for name, off in [('COP    $FFF0', 0x7FF0), ('ABORT  $FFF5', 0x7FF5),
                  ('NMI    $FFF7', 0x7FF7), ('RESET  $FFF9', 0x7FF9),
                  ('IRQ/BRK$FFFB', 0x7FFB)]:
    v = int.from_bytes(d[off:off + 3], 'little')
    print(f"  {name}  file {off:#08x}: {v:06X}   bytes={d[off:off+3].hex(' ')}")

print()
print("=" * 72)
print("C) CODIGO DE INICIO")
print("=" * 72)
print("file 0x0000 (= $00:8000 en LoROM):")
print(hexdump(0x0000, 0x40))

print()
print("=" * 72)
print("D) CAMPOS DE CABECERA, interpretados desde $FFC0")
print("=" * 72)
b = 0x7FB0
title = d[b + 0x10:b + 0x25].rstrip(b'\x00 ').decode('latin-1')
ext = d[b:b + 0x10].rstrip(b'\x00 ').decode('latin-1')
print(f"  Titulo extendido  $FFB0 : '{ext}'")
print(f"  Titulo            $FFC0 : '{title}'")
print(f"  Maker code        $FFD5 : {d[b+0x25]:02X} {d[b+0x26]:02X}  "
      f"('{chr(d[b+0x25])}{chr(d[b+0x26])}')")
print(f"  Game code         $FFD7 : '{d[b+0x27:b+0x2B].decode('latin-1')}'")
print(f"  Fixed byte        $FFDB : {d[b+0x2B]:02X}   (33h=LoROM, 35h=HiROM)")
print(f"  Expansion RAM     $FFDC : {d[b+0x2C]:02X}")
print(f"  Version           $FFDD : {d[b+0x2D]:02X}")
print(f"  ROM size code     $FFDE : {d[b+0x2E]:02X} -> {0x400 << d[b+0x2E]:,} bytes")
print(f"  RAM size code     $FFE0 : {d[b+0x30]:02X}")
print(f"  Dest code         $FFE2 : {d[b+0x32]:02X}  (00=JP 01=US 02=EU 0C=ES 0D=DE...)")
print(f"  Native copro      $FFDC : {d[b+0x2C]:02X}")
print(f"  Checksum (ext)    $FFEC : {int.from_bytes(d[b+0x3C:b+0x3E],'little'):#06x}"
      f" / compl {int.from_bytes(d[b+0x38:b+0x3A],'little'):#06x}")

cs = r.computed_checksum()
print()
print(f"  Checksum calculado sobre el fichero: {cs:#06x}  (complemento {0xFFFF^cs:#06x})")

print()
print("=" * 72)
print("E) MAPA DE OCUPACION DE BANCOS (bytes no vacios)")
print("=" * 72)
for bnk in range(r.nbanks):
    off = bnk * 0x8000
    nb = sum(1 for x in d[off:off + 0x8000] if x not in (0x00, 0xFF))
    bar = '#' * int(nb / 32768 * 46)
    print(f"  bank {bnk:2d} (${bnk*0x8000:06X})  {nb:5d}  {bar}")
