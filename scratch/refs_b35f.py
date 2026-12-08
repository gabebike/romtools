from pathlib import Path
import sys
sys.path.insert(0, str(Path(r"R:\Documents\Proyecto predeterminado\romtools")))
from snes import SNESRom
r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
def find(name, pat):
    hits=[]; i=0
    while True:
        i=d.find(pat,i)
        if i<0: break
        hits.append(r.offset_to_addr(i)); i+=1
    print(name, ["%06X"%h for h in hits])
find("JSR B35F", bytes.fromhex("205fb3"))
find("JMP B35F", bytes.fromhex("4c5fb3"))
find("JSR B9A6", bytes.fromhex("20a6b9"))
find("JMP B9A6", bytes.fromhex("4ca6b9"))
find("JSR B9B0?", bytes.fromhex("20b0b9"))
find("JSL 81B35F", bytes.fromhex("225fb381"))
find("JMP B048", bytes.fromhex("4c48b0"))
find("JSR B048", bytes.fromhex("2048b0"))
# dump B000..B0A0 raw to see tables
o=r.to_offset(0x01B000)
b=d[o:o+0xc0]
for i in range(0,len(b),16):
    print("%06X  %s"%(0x01B000+i,b[i:i+16].hex(" ")))
