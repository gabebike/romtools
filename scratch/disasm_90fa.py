from pathlib import Path
import sys
sys.path.insert(0, str(Path(r"R:\Documents\Proyecto predeterminado\romtools")))
from snes import SNESRom
from disasm import disasm_range
r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
out = Path(r"C:\Users\gab3\AppData\Local\Temp\90fa.txt")
with out.open("w",encoding="utf-8") as f:
    f.write("RAW 90E4..9218:\n")
    o=r.to_offset(0x0190E4)
    for i in range(0,0x138,16):
        f.write("  %06X  %s\n"%(0x0190E4+i,d[o+i:o+i+16].hex(" ")))
    for ini,fin,tit in [(0x0190FA,0x019184,"TOSS? 90FA..9184"),(0x019184,0x0191CB,"STATE4 9184..91CB"),(0x0191CB,0x01920E,"STATE6 91CB..920E"),(0x01920E,0x0192AC,"STATE8 920E..92AC"),(0x0192AC,0x019380,"STATE10? 92AC..9380")]:
        f.write("\n=== %s ===\n"%tit)
        for i in disasm_range(d,r.to_offset,r.offset_to_addr,r.to_offset(ini),(fin-ini)*2,m=1,x=1):
            if i.addr>=fin: break
            o=r.to_offset(i.addr); bb=d[o:o+i.size]
            f.write("  %06X  %-14s  %s\n"%(i.addr,bb.hex(" "),i.text))
print("OK",out)
