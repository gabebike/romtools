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
find("JSR B439", bytes.fromhex("2039b4"))
find("JSL 81B439", bytes.fromhex("2239b481"))
find("JSR B553", bytes.fromhex("2053b5"))
find("JSR A56A", bytes.fromhex("206aa5"))
find("JMP A56A", bytes.fromhex("4c6aa5"))
find("JSR A5DA", bytes.fromhex("20daa5"))
find("JSR A247", bytes.fromhex("2047a2"))
find("JSR A448", bytes.fromhex("2048a4"))
find("LDA 1096,Y", bytes.fromhex("b99610"))
find("BIT #8000", bytes.fromhex("890080"))
find("BIT #C0C0", bytes.fromhex("89c0c0"))
find("LDA 1402", bytes.fromhex("ad0214"))
find("STA 1402", bytes.fromhex("8d0214"))
find("LDA 0158", bytes.fromhex("ad5801"))
find("STA 1002,Y", bytes.fromhex("990210"))
