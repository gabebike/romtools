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
    print(name, ["%06X"%h for h in hits][:40], "n=",len(hits))
find("FC2913", bytes.fromhex("fc2913"))
find("FC2F2F", bytes.fromhex("fc2f2f"))
find("bloque 9C15BA20", bytes.fromhex("9c15ba20"))
find("bloque 9F158E20", bytes.fromhex("9f158e20"))
find("tabla 6B80A280", bytes.fromhex("6b80a280"))
find("A56A", bytes.fromhex("6aa5"))
