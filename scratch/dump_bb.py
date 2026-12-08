from pathlib import Path
import sys
sys.path.insert(0, str(Path(r"R:\Documents\Proyecto predeterminado\romtools")))
from snes import SNESRom
r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
def dump(a, n):
    o = r.to_offset(a)
    b = d[o:o+n]
    for i in range(0, n, 16):
        chunk = b[i:i+16]
        print("%06X  %s  %s" % (a+i, chunk.hex(" "), "".join(chr(c) if 32 <= c < 127 else "." for c in chunk)))
dump(0x01BB40, 0x1C0)
