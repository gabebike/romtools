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
find("JSL 8186B1", bytes.fromhex("22b18681"))
find("JML 8186B1?", bytes.fromhex("5cb18681"))
