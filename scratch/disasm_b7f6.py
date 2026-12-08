from pathlib import Path
import sys
sys.path.insert(0, str(Path(r"R:\Documents\Proyecto predeterminado\romtools")))
from snes import SNESRom
from disasm import disasm_range
r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
def find(name, pat):
    hits=[]; i=0
    while True:
        i=d.find(pat,i)
        if i<0: break
        hits.append(r.offset_to_addr(i)); i+=1
    print(name, ["%06X"%h for h in hits])
find("JMP B439", bytes.fromhex("4c39b4"))
find("JMP B2?? word search", bytes.fromhex("4c"))
out = Path(r"C:\Users\gab3\AppData\Local\Temp\b7f6.txt")
with out.open("w",encoding="utf-8") as f:
    for ini,fin,tit in [(0x01B2A0,0x01B439,"B2A0..B439"),(0x01B7F6,0x01B99F,"B7F6..B99F")]:
        f.write("\n=== %s ===\n"%tit)
        for i in disasm_range(d,r.to_offset,r.offset_to_addr,r.to_offset(ini),(fin-ini)*2,m=1,x=1):
            if i.addr>=fin: break
            o=r.to_offset(i.addr); bb=d[o:o+i.size]
            f.write("  %06X  %-14s  %s\n"%(i.addr,bb.hex(" "),i.text))
print("OK",out)
