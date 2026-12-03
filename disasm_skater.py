import sys, struct
sys.path.insert(0, r"R:\Documents\Proyecto predeterminado\romtools")
from snes import SNESRom
from disasm import disasm_range

ROM = r"R:\win\Smash Tennis (Europe).sfc"
rom = SNESRom(ROM)
data = rom.data

def dump_code(snes_start, count, m=0, x=0):
    off = rom.to_offset(snes_start)
    print(f"=== DISASM ${snes_start:06X} (file 0x{off:06X}) m={m} x={x} ===")
    for ins in disasm_range(data, rom.to_offset, lambda o: (snes_start & 0xFF0000) | (0x8000 + (o % 0x8000)), off, count, m=m, x=x):
        print(f"{ins.addr:06X}  {ins.op:02X} {ins.operand.hex(' '):9s}  {ins.text}")

# Dump code sections before tables
dump_code(0x81D150, 90, m=0, x=0)
dump_code(0x81D2B0, 120, m=0, x=0)
dump_code(0x81D680, 160, m=0, x=0)
dump_code(0x81D900, 130, m=0, x=0)

print("\n=== ALL DESCRIPTORS FROM $81:D3A1 TO $81:D8E0 ===")
# Inspect pointer tables pointing into $D3xx..$D8xx
# Search Bank $81 for 16-bit pointers in range D3A0..D600
b81 = data[rom.to_offset(0x818000):rom.to_offset(0x81FFFF)+1]
print("16-bit words in Bank $81 in D3A0..D5A0 (likely anim pointer tables):")
for i in range(0, len(b81) - 1, 1):
    w = struct.unpack_from("<H", b81, i)[0]
    if w in (0xD3A9, 0xD3BB, 0xD3CD, 0xD3DF, 0xD465, 0xD487, 0xD4ED, 0xD844):
        print(f"  ptr ${0x818000+i:06X} -> ${0x810000+w:04X} (neighbor words: {[hex(struct.unpack_from('<H', b81, max(0, i+k*2))[0]) for k in range(-2, 14) if i+k*2+1 < len(b81)]})")
