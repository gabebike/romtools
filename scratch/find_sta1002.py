from pathlib import Path
import sys
sys.path.insert(0, r"R:\Documents\Proyecto predeterminado\romtools")
from snes import SNESRom
from disasm import disasm_range
r=SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d=r.data
pat=bytes.fromhex("990210")
seen=[]
for i in range(len(d)-3):
    if d[i:i+3]==pat:
        try: a=r.offset_to_addr(i)
        except Exception: continue
        if 0x018000<=a<0x01C000 or 0x009000<=a<0x00C000:
            seen.append(a)
print("escrituras STA $1002,Y:",len(seen))
for a in seen:
    ini=max(0,a-10); fin=a+4
    ops=[]
    for ins in disasm_range(d,r.to_offset,r.offset_to_addr,r.to_offset(ini),fin-ini,m=1,x=1):
        if ins.addr>=fin: break
        o=r.to_offset(ins.addr); bb=d[o:o+ins.size]
        ops.append("%06X %-10s %s"%(ins.addr,bb.hex(" "),ins.text))
    print(" | ".join(ops))
