import sys, struct
sys.path.insert(0, r"R:\Documents\Proyecto predeterminado\romtools")
from snes import SNESRom
from disasm import disasm_one

ROM = r"R:\win\Smash Tennis (Europe).sfc"
rom = SNESRom(ROM)
data = rom.data

def show(start, end, m=1, x=1):
    off = rom.to_offset(start)
    eoff = rom.to_offset(end)
    bank = (start >> 16) & 0xFF
    print(f"=== ${start:06X}..${end:06X} ===")
    while off < eoff:
        addr = (bank << 16) | (0x8000 + (off % 0x8000))
        ins = disasm_one(data, off, addr, m, x)
        print(f"{addr:06X}  {data[off:off+ins.size].hex(' '):12s}  {ins.text}")
        if ins.op in (0xC2, 0xE2):
            m = 1 if (ins.flags_after >> 5) & 1 else 0
            x = 1 if (ins.flags_after >> 4) & 1 else 0
        off += ins.size

# Check exact bytes around D355..D38A and D268..D28A
print("HEX D355..D38A:", data[rom.to_offset(0x81D355):rom.to_offset(0x81D38A)].hex(' '))
print("HEX D26B..D28A:", data[rom.to_offset(0x81D26B):rom.to_offset(0x81D28A)].hex(' '))
show(0x81D359, 0x81D388)
show(0x82E960, 0x82EA40)
