import sys, struct
sys.path.insert(0, r"R:\Documents\Proyecto predeterminado\romtools")
from snes import SNESRom
from disasm import disasm_one

ROM = r"R:\win\Smash Tennis (Europe).sfc"
rom = SNESRom(ROM)
data = rom.data

def dis_clean(start, end, m=1, x=1):
    off = rom.to_offset(start)
    eoff = rom.to_offset(end)
    print(f"=== ${start:06X}..${end:06X} ===")
    while off < eoff:
        addr = 0x818000 + (off % 0x8000)
        ins = disasm_one(data, off, addr, m, x)
        print(f"{addr:06X}  {data[off:off+ins.size].hex(' '):12s}  {ins.text}")
        if ins.op in (0xC2, 0xE2):
            m = 1 if (ins.flags_after >> 5) & 1 else 0
            x = 1 if (ins.flags_after >> 4) & 1 else 0
        off += ins.size

# Disassemble exact state handlers of $81:D26F and also find callers/dispatcher in $81/$82
dis_clean(0x81D355, 0x81D3A9)
print()
# Search for who references $1800, $1802 or calls $D26F / $D595 / $D158 / $C8xx
for name, word in [("D26F", 0xD26F), ("D270", 0xD270), ("D595", 0xD595), ("D597", 0xD597), ("1800", 0x1800)]:
    pat = struct.pack("<H", word)
    p = 0
    hits = []
    while True:
        p = data.find(pat, p)
        if p < 0: break
        b = p // 0x8000
        l = 0x8000 + (p % 0x8000)
        hits.append(f"${((b+0x80)<<16)|l:06X}")
        p += 1
    print(f"Refs to ${word:04X} ({name}): {hits}")
