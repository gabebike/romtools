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
        if ins is None:
            print(f"{addr:06X}  .DB ${data[off]:02X}")
            off += 1
            continue
        print(f"{addr:06X}  {data[off:off+ins.size].hex(' '):12s}  {ins.text}")
        if ins.op in (0xC2, 0xE2):
            m = 1 if (ins.flags_after >> 5) & 1 else 0
            x = 1 if (ins.flags_after >> 4) & 1 else 0
        off += ins.size

show(0x82CCF0, 0x82CDD0)
print()
show(0x82E910, 0x82E9C0)
