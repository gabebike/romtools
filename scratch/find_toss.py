from pathlib import Path
import sys
sys.path.insert(0, r"R:\Documents\Proyecto predeterminado\romtools")
from snes import SNESRom
r=SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d=r.data
pats={
 "LDA#20;STA0126":bytes.fromhex("a920008d2601"),
 "STA0126":bytes.fromhex("8d2601"),
 "STA1426":bytes.fromhex("8d2614"),
 "STA1402":bytes.fromhex("8e0214"),
 "DEC1002":bytes.fromhex("3a3a990210"),
}
for name,p in pats.items():
    print("==",name)
    n=0
    for i in range(len(d)-len(p)):
        if d[i:i+len(p)]==p:
            try: a=r.offset_to_addr(i)
            except Exception: continue
            if 0x018000<=a<0x01C000 or 0x009000<=a<0x00C000:
                print("  %06X"%a); n+=1
                if n>=20: break
