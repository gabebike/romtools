import sys, struct
sys.path.insert(0, r"R:\Documents\Proyecto predeterminado\romtools")
from snes import SNESRom
from disasm import disasm_one

ROM = r"R:\win\Smash Tennis (Europe).sfc"
rom = SNESRom(ROM)
data = rom.data

# Find ALL callers of JSL $8186B1 (22 B1 86 81)
print("=== All callers of JSL $8186B1 (object spawner) ===")
p = 0
while True:
    p = data.find(b"\x22\xB1\x86\x81", p)
    if p < 0: break
    bank = p // 0x8000
    lo = 0x8000 + (p % 0x8000)
    snes = ((bank + 0x80) << 16) | lo
    ctx = data[max(0,p-18):p+4].hex(' ')
    print(f"  ${snes:06X}: {ctx}")
    p += 1

# Also disassemble $81:86B1 (the object spawner) and check $D260..$D290 + $D350..$D385 + $82:E99B..$82:E9C5
for name, s, e, m, x in [
    ("$81:86B1 object spawner", 0x8186B1, 0x8186FC, 1, 1),
    ("$81:D268..D2A5", 0x81D26C, 0x81D2A6, 1, 1),
    ("$82:E99B..E9BD", 0x82E99B, 0x82E9BD, 1, 1),
]:
    off = rom.to_offset(s)
    eoff = rom.to_offset(e)
    bank = (s >> 16) & 0xFF
    print(f"\n=== {name} ===")
    while off < eoff:
        addr = (bank << 16) | (0x8000 + (off % 0x8000))
        ins = disasm_one(data, off, addr, m, x)
        print(f"{addr:06X}  {data[off:off+ins.size].hex(' '):12s}  {ins.text}")
        if ins.op in (0xC2, 0xE2):
            m = 1 if (ins.flags_after >> 5) & 1 else 0
            x = 1 if (ins.flags_after >> 4) & 1 else 0
        off += ins.size
