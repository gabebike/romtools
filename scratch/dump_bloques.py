from pathlib import Path
import sys
sys.path.insert(0, str(Path(r"R:\Documents\Proyecto predeterminado\romtools")))
from snes import SNESRom
r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
base = r.to_offset(0x018000)
print("tabla 8000 (primeras 32 palabras):")
ptrs=[]
for i in range(32):
    w = d[base+2*i] | (d[base+2*i+1]<<8)
    ptrs.append(w)
print(" ".join("%04X"%p for p in ptrs))
print()
for i,p in enumerate(ptrs):
    if p < 0x8000 or p > 0xFFFF: continue
    o = r.to_offset(0x010000 | p)
    bloque = d[o:o+0x37]
    recA = bloque[0x0F:0x13]
    recB = bloque[0x13:0x17]
    print("blk %2d @%04X  +0F=%s  +13=%s  +17=%s" % (i,p,recA.hex(" "),recB.hex(" "),bloque[0x17:0x1B].hex(" ")))
