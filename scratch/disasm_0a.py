from pathlib import Path
import sys
sys.path.insert(0, str(Path(r"R:\Documents\Proyecto predeterminado\romtools")))
from snes import SNESRom
from disasm import disasm_range
r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
out = Path(r"C:\Users\gab3\AppData\Local\Temp\input_0a.txt")
with out.open("w",encoding="utf-8") as f:
    for ini,fin,tit in [(0x008AD0,0x008B60,"8AD0..8B60"),(0x00F280,0x00F2D0,"F280..F2D0")]:
        f.write("\n=== %s ===\n"%tit)
        for i in disasm_range(d,r.to_offset,r.offset_to_addr,r.to_offset(ini),(fin-ini)*2,m=1,x=1):
            if i.addr>=fin: break
            o=r.to_offset(i.addr); bb=d[o:o+i.size]
            f.write("  %06X  %-14s  %s\n"%(i.addr,bb.hex(" "),i.text))
print("OK",out)
def find(name, pat):
    hits=[]; i=0
    while True:
        i=d.find(pat,i)
        if i<0: break
        hits.append(r.offset_to_addr(i)); i+=1
    print(name, ["%06X"%h for h in hits][:20], "n=",len(hits))
find("LDA 4218", bytes.fromhex("ad1842"))
find("LDA 4219", bytes.fromhex("ad1942"))
find("LDA 421A", bytes.fromhex("ad1a42"))
find("STA 0A abs", bytes.fromhex("8d0a00"))
find("STZ 0A", bytes.fromhex("640a"))
