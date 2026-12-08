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
find("JSR 8BB8", bytes.fromhex("20b88b"))
find("JMP 8BB8", bytes.fromhex("4cb88b"))
find("JSL 818BB8", bytes.fromhex("22b88b81"))
find("JSR BB3A", bytes.fromhex("203abb"))
find("JMP BB3A", bytes.fromhex("4c3abb"))
find("JSL 81BB3A", bytes.fromhex("223abb81"))
find("JSR 8BA2", bytes.fromhex("20a28b"))
find("JMP 8BA2", bytes.fromhex("4ca28b"))
find("JSL 818B8B", bytes.fromhex("228b8b81"))
find("JSR 8B8B", bytes.fromhex("208b8b"))
