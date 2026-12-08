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
    print(name, ["%06X"%h for h in hits], "n=",len(hits))
refs("JSR 8BB8", bytes.fromhex("20b88b"))
refs("JSL 8BB8", bytes.fromhex("22b88b01"))
refs("JMP 8BB8", bytes.fromhex("4cb88b"))
refs("JMP (BB40)", bytes.fromhex("7c40bb"))
refs("JMP (BB40,X)", bytes.fromhex("7c40bb"))
refs("JMP (8BD0)", bytes.fromhex("7cd08b"))
refs("JMP (90F0)", bytes.fromhex("7cf090"))
refs("JSL 80B88B", bytes.fromhex("22b88b80"))
refs("JSR 90E4", bytes.fromhex("20e490"))
refs("JMP 90E4", bytes.fromhex("4ce490"))
refs("JSL 90E4", bytes.fromhex("22e49001"))
refs("JSL 8190E4", bytes.fromhex("22e49081"))
refs("LDA #$90E4", bytes.fromhex("a9e490"))
refs("LDX #$90E4", bytes.fromhex("a2e490"))
