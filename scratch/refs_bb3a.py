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
    print(name, ["%06X"%h for h in hits][:20], "n=",len(hits))
find("JSR BB3A", bytes.fromhex("203abb"))
find("JMP BB3A", bytes.fromhex("4c3abb"))
find("JSL BB3A", bytes.fromhex("223abb01"))
find("word BB3A", bytes.fromhex("3abb"))
find("JSL 81BB3A", bytes.fromhex("223abb81"))
find("JSR 8BB8 rel", bytes.fromhex("20b88b"))

out = Path(r"C:\Users\gab3\AppData\Local\Temp\bb00.txt")
with out.open("w",encoding="utf-8") as f:
    f.write("=== BB00..BB20 ===\n")
    for i in disasm_range(d,r.to_offset,r.offset_to_addr,r.to_offset(0x01BAF0),(0x01BB20-0x01BAF0)*2,m=1,x=1):
        if i.addr>=0x01BB20: break
        o=r.to_offset(i.addr); bb=d[o:o+i.size]
        f.write("  %06X  %-14s  %s\n"%(i.addr,bb.hex(" "),i.text))
    f.write("\n=== BCAB..BD00 raw ===\n")
    o=r.to_offset(0x01BCAB)
    for i in range(0,0x55,16):
        f.write("  %04X  %s\n"%(0xBCAB+i,d[o+i:o+i+16].hex(" ")))
print("OK",out)
