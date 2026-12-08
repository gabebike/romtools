from pathlib import Path
import sys
sys.path.insert(0, str(Path(r"R:\Documents\Proyecto predeterminado\romtools")))
from snes import SNESRom
r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
import re
pats = {
 "STA $10A0,X": bytes.fromhex("9da010"),
 "STA $10A0,Y": bytes.fromhex("99a010"),
 "STA $10A0":   bytes.fromhex("8da010"),
 "LDA $10A0,X": bytes.fromhex("bda010"),
 "LDA $10A0,Y": bytes.fromhex("b9a010"),
 "STA $109A,X": bytes.fromhex("9d9a10"),
 "STA $109A,Y": bytes.fromhex("999a10"),
 "LDA $109A,Y": bytes.fromhex("b99a10"),
 "STA $109E,Y": bytes.fromhex("999e10"),
 "DEC $109E,X": bytes.fromhex("de9e10"),
}
for name, p in pats.items():
    hits=[]
    i=0
    while True:
        i=d.find(p,i)
        if i<0: break
        hits.append(r.offset_to_addr(i))
        i+=1
    print(name, ["%06X"%h for h in hits])
