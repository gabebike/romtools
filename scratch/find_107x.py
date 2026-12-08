from pathlib import Path
import sys
sys.path.insert(0, r"R:\Documents\Proyecto predeterminado\romtools")
from snes import SNESRom
from disasm import disasm_range
r=SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d=r.data
for off,name in ((0x107c,"107C"),(0x107e,"107E"),(0x1080,"1080"),(0x1078,"1078"),(0x107a,"107A")):
    pat=bytes([0x99,off&0xff,off>>8])
    print("== STA $%s,Y"%name)
    n=0
    for i in range(len(d)-3):
        if d[i:i+3]==pat:
            try: a=r.offset_to_addr(i)
            except Exception: continue
            if 0x018000<=a<0x01C000:
                ini=max(0,a-16); fin=a+3
                ops=[]
                for ins in disasm_range(d,r.to_offset,r.offset_to_addr,r.to_offset(ini),fin-ini,m=1,x=1):
                    if ins.addr>=fin: break
                    o=r.to_offset(ins.addr); bb=d[o:o+ins.size]
                    ops.append("%06X %-10s %s"%(ins.addr,bb.hex(" "),ins.text))
                print("  "+" | ".join(ops)); n+=1
                if n>=6: break
