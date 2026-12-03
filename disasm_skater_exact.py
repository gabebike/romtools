import sys, struct
sys.path.insert(0, r"R:\Documents\Proyecto predeterminado\romtools")
from snes import SNESRom
from disasm import disasm_one

ROM = r"R:\win\Smash Tennis (Europe).sfc"
rom = SNESRom(ROM)
data = rom.data

# Find references to $81:D2..$81:D5 routines and callers of $D2xx/$D3xx
# First let's disassemble $81:D20C .. $81:D3A8 with m=1, x=1 (16-bit mode)
off = rom.to_offset(0x81D220)
end_off = rom.to_offset(0x81D3A9)
m, x = 1, 1
print("=== $81:D220..$81:D3A8 (m=1,x=1 = 16-bit) ===")
while off < end_off:
    addr = 0x818000 + (off % 0x8000)
    ins = disasm_one(data, off, addr, m, x)
    raw = data[off:off+ins.size].hex(' ')
    print(f"{addr:06X}  {raw:12s}  {ins.text}")
    if ins.op in (0xC2, 0xE2):
        m = 1 if (ins.flags_after >> 5) & 1 else 0
        x = 1 if (ins.flags_after >> 4) & 1 else 0
    off += ins.size

# Also disassemble BEFORE $81:D220: let's look from $81:D150..$81:D220 with m=1, x=1
print("\n=== $81:D150..$81:D220 (m=1,x=1 = 16-bit) ===")
off = rom.to_offset(0x81D150)
end_off = rom.to_offset(0x81D220)
m, x = 1, 1
while off < end_off:
    addr = 0x818000 + (off % 0x8000)
    ins = disasm_one(data, off, addr, m, x)
    raw = data[off:off+ins.size].hex(' ')
    print(f"{addr:06X}  {raw:12s}  {ins.text}")
    off += ins.size

# Dump ALL descriptors from $81:D3A9 to $81:D600!
print("\n=== RAW DESCRIPTORS $81:D3A9..$81:D5B0 ===")
o = rom.to_offset(0x81D3A9)
e = rom.to_offset(0x81D5B0)
while o < e:
    addr = 0x818000 + (o % 0x8000)
    cnt = struct.unpack_from("<H", data, o)[0]
    if 1 <= cnt <= 8 and o + 2 + cnt * 8 <= len(data):
        items = []
        for k in range(cnt):
            dx, dy, sz, ta = struct.unpack_from("<hhHH", data, o + 2 + k * 8)
            tile = ta & 0xFF
            attr = ta >> 8
            pal = (attr >> 1) & 7
            prio = (attr >> 4) & 3
            fh = (attr >> 6) & 1
            fv = (attr >> 7) & 1
            items.append(f"(dx={dx:3d}, dy={dy:3d}, sz={sz}, tile=0x{tile:02X}/{tile}, pal={pal}, prio={prio}, fh={fh}, fv={fv}, attr=0x{attr:02X})")
        print(f"${addr:06X} (cnt={cnt}): " + ", ".join(items))
        o += 2 + cnt * 8
    else:
        w = struct.unpack_from("<H", data, o)[0]
        print(f"${addr:06X}: WORD 0x{w:04X}")
        o += 2
