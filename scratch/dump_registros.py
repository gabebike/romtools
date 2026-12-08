from pathlib import Path
import sys
sys.path.insert(0, r"R:\Documents\Proyecto predeterminado\romtools")
from snes import SNESRom
r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
def rec(addr):
    o=r.to_offset(0x010000|addr)
    b=d[o:o+4]
    v=b[1]<<4
    if v>=0x800: v-=0x1000
    return b.hex(" "), "spd=%3d vz=%+4d g=%2d gt=%2d"%(b[0],v,b[2],b[3])
for a in range(0x8601,0x86B1,4):
    h,s=rec(a)
    print("%04X  %s  %s"%(a,h,s))
print()
o=r.to_offset(0x01806B); blk=d[o:o+0x37]
for a in range(0x0C,0x37,4):
    b=blk[a:a+4]; v=b[1]<<4
    if v>=0x800: v-=0x1000
    print("+%02X  %s  spd=%3d vz=%+4d g=%2d gt=%2d"%(a,b.hex(" "),b[0],v,b[2],b[3]))
