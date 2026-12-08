from pathlib import Path
import sys
sys.path.insert(0, str(Path(r"R:\Documents\Proyecto predeterminado\romtools")))
from snes import SNESRom
from disasm import disasm_range
r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
out = Path(r"C:\Users\gab3\AppData\Local\Temp\b35f.txt")
with out.open("w",encoding="utf-8") as f:
    for ini,fin,tit in [
        (0x01B061,0x01B0A5,"B061 tabla"),
        (0x01B35F,0x01B439,"B35F..B439"),
        (0x01B189,0x01B19D,"B189/B193 handlers"),
        (0x01A56A,0x01A620,"A56A..A620"),
        (0x01AF00,0x01AF80,"AF00..AF80"),
    ]:
        f.write("\n=== %s ===\n"%tit)
        for i in disasm_range(d,r.to_offset,r.offset_to_addr,r.to_offset(ini),(fin-ini)*2,m=1,x=1):
            if i.addr>=fin: break
            o=r.to_offset(i.addr); bb=d[o:o+i.size]
            f.write("  %06X  %-14s  %s\n"%(i.addr,bb.hex(" "),i.text))
print("OK",out)
