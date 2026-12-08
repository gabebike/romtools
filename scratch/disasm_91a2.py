from pathlib import Path
import sys
sys.path.insert(0, str(Path(r"R:\Documents\Proyecto predeterminado\romtools")))
from snes import SNESRom
from disasm import disasm_range
r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
out = Path(r"C:\Users\gab3\AppData\Local\Temp\91a2.txt")
with out.open("w",encoding="utf-8") as f:
    for ini,fin,tit in [(0x0190D0,0x0191D0,"90D0..91D0"),(0x01A1E0,0x01A260,"A1E0..A260")]:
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
    print(name, ["%06X"%h for h in hits][:40], "n=",len(hits))
find("LDA #$0380", bytes.fromhex("a98003"))
find("LDA #$0020", bytes.fromhex("a92000"))
find("LDA #$0002+STA1402", bytes.fromhex("a902008d0214"))
find("STA 1402,Y", bytes.fromhex("990214"))
find("STA 1402,X", bytes.fromhex("9d0214"))
find("STZ 1402", bytes.fromhex("9c0214"))
find("INC 1402", bytes.fromhex("ee0214"))
find("DEC 1402", bytes.fromhex("ce0214"))
