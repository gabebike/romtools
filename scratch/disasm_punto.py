from pathlib import Path
import sys
sys.path.insert(0, str(Path(r"R:\Documents\Proyecto predeterminado\romtools")))
from snes import SNESRom
from disasm import disasm_range
r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
out = Path(r"C:\Users\gab3\AppData\Local\Temp\punto.txt")
with out.open("w",encoding="utf-8") as f:
    for ini,fin,tit in [(0x019500,0x019630,"9500..9630"),(0x019630,0x019700,"9630..9700")]:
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
    print(name, ["%06X"%h for h in hits][:30], "n=",len(hits))
print("--- ---")
for nm,pat in [("LDA 10A0,Y","b9a010"),("STA 10A0,Y","99a010"),("STA 10A0 abs","8da010"),
               ("LDA 109E,Y","b99e10"),("STA 109E,Y","999e10"),("STA 109E abs","8d9e10"),
               ("LDA 10AA,Y","b9aa10"),("STA 10AA,Y","99aa10"),("STA 10AA abs","8daa10"),
               ("STA 0A","850a"),("LDA 0A","a50a"),("STA C0","85c0"),("LDA C0","a5c0")]:
    find(nm, bytes.fromhex(pat))
