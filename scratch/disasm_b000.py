from pathlib import Path
import sys
sys.path.insert(0, str(Path(r"R:\Documents\Proyecto predeterminado\romtools")))
from snes import SNESRom
from disasm import disasm_range
r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
for ini,fin,tit in [(0x01B000,0x01B0A5,"B000..B0A5"),(0x01B35F,0x01B440,"B35F..B440")]:
    print("=== %s ==="%tit)
    for i in disasm_range(d,r.to_offset,r.offset_to_addr,r.to_offset(ini),(fin-ini)*2,m=1,x=1):
        if i.addr>=fin: break
        o=r.to_offset(i.addr); bb=d[o:o+i.size]
        print("  %06X  %-14s  %s"%(i.addr,bb.hex(" "),i.text))
