from pathlib import Path
import sys
sys.path.insert(0, r"R:\Documents\Proyecto predeterminado\romtools")
from snes import SNESRom
r=SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d=r.data
# search for LDA #$0006 (a9 06 00) shortly followed by STA $1002,Y (99 02 10) within 16 bytes
pat1=bytes.fromhex("a90600")
pat2=bytes.fromhex("990210")
hits=[]
for i in range(len(d)-6):
    if d[i:i+3]==pat1:
        seg=d[i:i+24]
        j=seg.find(pat2)
        if j>=0:
            hits.append((i,j))
print("hits",len(hits))
for i,j in hits[:40]:
    addr=None
    try:
        addr=r.offset_to_addr(i)
    except Exception:
        addr=i
    print("%06X +%d"%(addr,j))
