import sys, struct
sys.path.insert(0, r"R:\Documents\Proyecto predeterminado\romtools")
from snes import SNESRom
from disasm import disasm_one

ROM = r"R:\win\Smash Tennis (Europe).sfc"
rom = SNESRom(ROM)
data = rom.data

def dis_block(snes_start, snes_end, m=1, x=1):
    off = rom.to_offset(snes_start)
    end = rom.to_offset(snes_end)
    print(f"=== ${snes_start:06X}..${snes_end:06X} ===")
    while off < end:
        addr = 0x818000 + (off % 0x8000)
        ins = disasm_one(data, off, addr, m, x)
        raw = data[off:off+ins.size].hex(' ')
        print(f"{addr:06X}  {raw:12s}  {ins.text}")
        if ins.op in (0xC2, 0xE2):
            m = 1 if (ins.flags_after >> 5) & 1 else 0
            x = 1 if (ins.flags_after >> 4) & 1 else 0
        off += ins.size

# Check entry table before D220 and also D5A0..D794
dis_block(0x81D5A0, 0x81D794)
print("\n=== JUMP TABLE / CONSTANTS AT $81D794..$81D8F0 ===")
o = rom.to_offset(0x81D794)
for k in range(0, 0x80, 2):
    w = struct.unpack_from("<H", data, o + k)[0]
    print(f"${0x81D794+k:06X}: ${w:04X}", end="  " if (k//2)%6!=5 else "\n")
print()
