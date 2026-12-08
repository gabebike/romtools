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
find("STA 1000,Y", bytes.fromhex("990010"))
find("STA 1000,X", bytes.fromhex("9d0010"))
find("STA 1000", bytes.fromhex("8d0010"))
find("#$8BB8", bytes.fromhex("a9b88b"))
find("#$BB3A", bytes.fromhex("a93abb"))
find("#$8B17", bytes.fromhex("a9178b"))
find("LDA 1000,Y", bytes.fromhex("b90010"))
find("LDA 1000,X", bytes.fromhex("bd0010"))
