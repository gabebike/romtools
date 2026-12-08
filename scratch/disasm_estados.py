from pathlib import Path
import sys
sys.path.insert(0, str(Path(r"R:\Documents\Proyecto predeterminado\romtools")))
from snes import SNESRom
from disasm import disasm_range
r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
out = Path(r"C:\Users\gab3\AppData\Local\Temp\estados_disasm.txt")
RANGOS = [
 (0x01A0B8,0x01A190,"A0B8"),
 (0x01A49B,0x01A5E8,"A49B..A5E8"),
 (0x01A56A,0x01A676,"A56A..A676"),
 (0x01A676,0x01A704,"A676..A704"),
 (0x01A6BD,0x01A747,"A6BD..A747"),
 (0x01B99F,0x01BB40,"B99F..BB40 (estado 0)"),
 (0x01BCAB,0x01BE00,"BCAB..BE00 (estado 8)"),
]
with out.open("w",encoding="utf-8") as f:
    for ini,fin,tit in RANGOS:
        f.write("\n=== %s ===\n"%tit)
        for i in disasm_range(d,r.to_offset,r.offset_to_addr,r.to_offset(ini),(fin-ini)*2,m=0,x=1):
            if i.addr>=fin: break
            o=r.to_offset(i.addr); bb=d[o:o+i.size]
            f.write("  %06X  %-14s  %s\n"%(i.addr,bb.hex(" "),i.text))
print("OK ->",out)
