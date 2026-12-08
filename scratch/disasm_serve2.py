from pathlib import Path
import sys
sys.path.insert(0, str(Path(r"R:\Documents\Proyecto predeterminado\romtools")))
from snes import SNESRom
from disasm import disasm_range
r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
def dump(a,n):
    o=r.to_offset(a); b=d[o:o+n]
    for i in range(0,n,16):
        print("%06X  %s"%(a+i,b[i:i+16].hex(" ")))
print("--- raw 8BC0..8C60 ---")
dump(0x018BC0,0xa0)
out = Path(r"C:\Users\gab3\AppData\Local\Temp\serve2.txt")
with out.open("w",encoding="utf-8") as f:
    for ini,fin,tit in [(0x018C3D,0x018F00,"8C3D..8F00"),(0x01AA37,0x01AB40,"AA37"),(0x01AE96,0x01AF20,"AE96"),(0x0190B5,0x019130,"90B5")]:
        f.write("\n=== %s ===\n"%tit)
        for i in disasm_range(d,r.to_offset,r.offset_to_addr,r.to_offset(ini),(fin-ini)*2,m=1,x=1):
            if i.addr>=fin: break
            o=r.to_offset(i.addr); bb=d[o:o+i.size]
            f.write("  %06X  %-14s  %s\n"%(i.addr,bb.hex(" "),i.text))
print("OK",out)
