from pathlib import Path
import sys
sys.path.insert(0, str(Path(r"R:\Documents\Proyecto predeterminado\romtools")))
from snes import SNESRom
from disasm import disasm_range
r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

def refs(name, pat):
    hits=[]; i=0
    while True:
        i=d.find(pat,i)
        if i<0: break
        hits.append(r.offset_to_addr(i)); i+=1
    print(name, ["%06X"%h for h in hits])

print("--- escritores de pelota ---")
refs("STA 1426", bytes.fromhex("8d2614"))
refs("STZ 1426", bytes.fromhex("9c2614"))
refs("STA 1433", bytes.fromhex("8d3314"))
refs("STA 142B", bytes.fromhex("8d2b14"))
refs("STA 142F", bytes.fromhex("8d2f14"))
refs("STA 1402", bytes.fromhex("8d0214"))
print("--- callers de 8BC0 ---")
refs("JSR 8BC0", bytes.fromhex("20c08b"))
refs("JMP 8BC0", bytes.fromhex("4cc08b"))
refs("JSL 8BC0", bytes.fromhex("22c08b81"))

out = Path(r"C:\Users\gab3\AppData\Local\Temp\serve3.txt")
with out.open("w",encoding="utf-8") as f:
    for ini,fin,tit in [(0x018C45,0x018CEB,"8C45..8CEB"),(0x0186DA,0x018706,"86DA..8706")]:
        f.write("\n=== %s ===\n"%tit)
        for i in disasm_range(d,r.to_offset,r.offset_to_addr,r.to_offset(ini),(fin-ini)*2,m=1,x=1):
            if i.addr>=fin: break
            o=r.to_offset(i.addr); bb=d[o:o+i.size]
            f.write("  %06X  %-14s  %s\n"%(i.addr,bb.hex(" "),i.text))
print("OK",out)
