from pathlib import Path
import sys
sys.path.insert(0, str(Path(r"R:\Documents\Proyecto predeterminado\romtools")))
from snes import SNESRom
r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
def refs(name, pat):
    hits=[]; i=0
    while True:
        i=d.find(pat,i)
        if i<0: break
        hits.append(r.offset_to_addr(i)); i+=1
    print(name, ["%06X"%h for h in hits])
refs("STA 1074,Y", bytes.fromhex("997410"))
refs("STA 1074", bytes.fromhex("8d7410"))
refs("LDA 1074,Y", bytes.fromhex("b97410"))
refs("STA 1074,X", bytes.fromhex("9d7410"))
refs("LDA 8601", bytes.fromhex("ad0186"))
refs("LDA 8601,X", bytes.fromhex("bd0186"))
refs("LDA 8601,Y", bytes.fromhex("b90186"))
refs("$8601 imm", bytes.fromhex("0186"))
