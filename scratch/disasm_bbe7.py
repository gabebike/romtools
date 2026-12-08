from pathlib import Path
import sys
sys.path.insert(0, str(Path(r"R:\Documents\Proyecto predeterminado\romtools")))
from snes import SNESRom
from disasm import disasm_range
r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
out = Path(r"C:\Users\gab3\AppData\Local\Temp\bbe7.txt")
with out.open("w",encoding="utf-8") as f:
    for ini,fin,tit in [(0x01BBE7,0x01BCAB,"BBE7..BCAB"),(0x01B19D,0x01B247,"B19D..B247"),(0x01AFA2,0x01B000,"AFA2..B000")]:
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
print("--- escritores ---")
for nm,pat in [("STA 108C", "998c10"),("STA 108C abs","8d8c10"),("STA 108C,X","9d8c10"),
               ("STA 0148","8d4801"),("STZ 0148","9c4801"),("INC 014A","ee4a01"),("DEC 014A","ce4a01"),
               ("STA 014A","8d4a01"),("STZ 014A","9c4a01"),("STA 014E","8d4e01"),("STZ 014E","9c4e01"),
               ("DEC 014E","ce4e01"),("INC 014E","ee4e01"),("STA 015E","8d5e01"),("STZ 015E","9c5e01"),
               ("STA 10AA","8d aa 10".replace(" ","")),("STA 10A0","8da010")]:
    find(nm, bytes.fromhex(pat))
