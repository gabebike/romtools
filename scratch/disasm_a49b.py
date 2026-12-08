from pathlib import Path
import sys
sys.path.insert(0, str(Path(r"R:\Documents\Proyecto predeterminado\romtools")))
from snes import SNESRom
from disasm import disasm_range
r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
out = Path(r"C:\Users\gab3\AppData\Local\Temp\a49b.txt")
with out.open("w",encoding="utf-8") as f:
    f.write("\n=== A49B..A620 ===\n")
    for i in disasm_range(d,r.to_offset,r.offset_to_addr,r.to_offset(0x01A49B),(0x01A620-0x01A49B)*2,m=1,x=1):
        if i.addr>=0x01A620: break
        o=r.to_offset(i.addr); bb=d[o:o+i.size]
        f.write("  %06X  %-14s  %s\n"%(i.addr,bb.hex(" "),i.text))
print("OK",out)
