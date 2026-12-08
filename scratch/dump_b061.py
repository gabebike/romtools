from pathlib import Path
import sys
sys.path.insert(0, r"R:\Documents\Proyecto predeterminado\romtools")
from snes import SNESRom
r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
o = r.to_offset(0x01B061)
for i in range(34):
    w = d[o+2*i] | (d[o+2*i+1] << 8)
    print("%2d  0x%02X -> %04X" % (i, 2*i, w))
