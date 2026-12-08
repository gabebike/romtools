from pathlib import Path
import sys
sys.path.insert(0, str(Path(r"R:\Documents\Proyecto predeterminado\romtools")))
from snes import SNESRom
from disasm import disasm_range
r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
out = Path(r"C:\Users\gab3\AppData\Local\Temp\bb40.txt")
with out.open("w",encoding="utf-8") as f:
    for ini,fin,tit in [
        (0x01BB40,0x01BCC0,"BB40..BCC0"),
        (0x018BB8,0x018C45,"8BB8..8C45"),
    ]:
        f.write("\n=== %s ===\n"%tit)
        for i in disasm_range(d,r.to_offset,r.offset_to_addr,r.to_offset(ini),(fin-ini)*2,m=1,x=1):
            if i.addr>=fin: break
            o=r.to_offset(i.addr); bb=d[o:o+i.size]
            f.write("  %06X  %-14s  %s\n"%(i.addr,bb.hex(" "),i.text))
    f.write("\n=== B247..B277 raw ===\n")
    f.write(d[r.to_offset(0x01B247):r.to_offset(0x01B277)].hex(" "))
print("OK",out)
