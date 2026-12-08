from pathlib import Path
import sys
sys.path.insert(0, str(Path(r"R:\Documents\Proyecto predeterminado\romtools")))
from snes import SNESRom
from disasm import disasm_range
r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
out = Path(r"C:\Users\gab3\AppData\Local\Temp\serve4.txt")
with out.open("w",encoding="utf-8") as f:
    for ini,fin,tit in [
        (0x018CEB,0x018D4A,"8CEB..8D4A"),
        (0x018D4A,0x018E20,"8D4A..8E20"),
        (0x018A7C,0x018AB0,"8A7C..8AB0"),
        (0x01AE96,0x01AF00,"AE96..AF00"),
        (0x0190B5,0x0190E4,"90B5..90E4"),
        (0x01B19D,0x01B247,"B19D..B247"),
        (0x01B9A6,0x01BA40,"B9A6..BA40"),
    ]:
        f.write("\n=== %s ===\n"%tit)
        for i in disasm_range(d,r.to_offset,r.offset_to_addr,r.to_offset(ini),(fin-ini)*2,m=1,x=1):
            if i.addr>=fin: break
            o=r.to_offset(i.addr); bb=d[o:o+i.size]
            f.write("  %06X  %-14s  %s\n"%(i.addr,bb.hex(" "),i.text))
print("OK",out)
