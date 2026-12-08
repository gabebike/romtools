from pathlib import Path
import sys
sys.path.insert(0, r"R:\Documents\Proyecto predeterminado\romtools")
from snes import SNESRom
from disasm import disasm_range
r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
out = Path(r"C:\Users\gab3\AppData\Local\Temp\serve5.txt")
with out.open("w",encoding="utf-8") as f:
    for ini,fin,tit in [(0x0190B5,0x0190E4,"90B5..90E4"),(0x01B0ED,0x01B11C,"B0ED..B11C"),(0x01B11C,0x01B172,"B11C..B172"),(0x01B172,0x01B1A0,"B172..B1A0")]:
        f.write("\n=== %s ===\n"%tit)
        for i in disasm_range(d,r.to_offset,r.offset_to_addr,r.to_offset(ini),(fin-ini)*2,m=1,x=1):
            if i.addr>=fin: break
            o=r.to_offset(i.addr); bb=d[o:o+i.size]
            f.write("  %06X  %-14s  %s\n"%(i.addr,bb.hex(" "),i.text))
print("OK")
