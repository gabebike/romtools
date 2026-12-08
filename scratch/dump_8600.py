from pathlib import Path
import sys
sys.path.insert(0, str(Path(r"R:\Documents\Proyecto predeterminado\romtools")))
from snes import SNESRom
r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
o = r.to_offset(0x018600)
print("ROM $01:8600..86C0 (16 bytes/line):")
for i in range(0, 0xC0, 16):
    print("  %04X  %s" % (0x8600+i, d[o+i:o+i+16].hex(" ")))
o2 = r.to_offset(0x01806B)
print("\nbloque 0 completo @806B (0x37):")
b = d[o2:o2+0x37]
for i in range(0, 0x37, 16):
    print("  +%02X  %s" % (i, b[i:i+16].hex(" ")))
print("\nestructura por registros de 4 bytes, desde +0x0C:")
for off in range(0x0C, 0x37, 4):
    print("  +%02X  %s" % (off, b[off:off+4].hex(" ")))
