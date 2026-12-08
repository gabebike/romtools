from pathlib import Path
import sys
sys.path.insert(0, r"R:\Documents\Proyecto predeterminado\romtools")
from snes import SNESRom
from disasm import disasm_range
r=SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d=r.data
out=Path(r"C:\Users\gab3\AppData\Local\Temp\serve_body.txt")
ini,fin=0x018C45,0x018CEB
with out.open("w",encoding="utf-8") as f:
    for i in disasm_range(d,r.to_offset,r.offset_to_addr,r.to_offset(ini),fin-ini,m=1,x=1):
        if i.addr>=fin: break
        o=r.to_offset(i.addr); bb=d[o:o+i.size]
        f.write("  %06X  %-14s  %s\n"%(i.addr,bb.hex(" "),i.text))
print(out)
