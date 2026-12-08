from pathlib import Path
import sys
sys.path.insert(0, r"R:\Documents\Proyecto predeterminado\romtools")
from snes import SNESRom
r=SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d=r.data
def show(a,b):
    o=r.to_offset(0x010000|a)
    for i in range(a,b,4):
        bb=d[r.to_offset(0x010000|i):][:4]
        v=bb[1]<<4
        if v>=0x800: v-=0x1000
        print("%04X  %s  spd=%3d vz=%+4d g=%2d gt=%2d"%(i,bb.hex(" "),bb[0],v,bb[2],bb[3]))
print("== 8681..86B1 ==")
show(0x8681,0x86B1)
print()
print("== bloque 0 (806B..80A2) ==")
show(0x806B,0x80A2)
