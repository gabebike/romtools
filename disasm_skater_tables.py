import sys, struct
sys.path.insert(0, r"R:\Documents\Proyecto predeterminado\romtools")
from snes import SNESRom
from disasm import disasm_one

ROM = r"R:\win\Smash Tennis (Europe).sfc"
rom = SNESRom(ROM)
data = rom.data

# Find who calls $D270 / $D26F / $D595 and what is at $81:D35B..$81:D3A9!
off = rom.to_offset(0x81D35B)
end = rom.to_offset(0x81D3A9)
m, x = 1, 1
print("=== $81:D35B..$81:D3A9 (exact!) ===")
while off < end:
    addr = 0x818000 + (off % 0x8000)
    ins = disasm_one(data, off, addr, m, x)
    print(f"{addr:06X}  {data[off:off+ins.size].hex(' '):12s}  {ins.text}")
    off += ins.size

# Find where $81:D26E or $81:D270 is called or referenced in table
print("\n=== References to D26E..D273 or D594..D59D ===")
for tgt in range(0xD26B, 0xD276):
    pat = struct.pack("<H", tgt)
    idx = 0
    while True:
        idx = data.find(pat, idx)
        if idx < 0: break
        b = idx // 0x8000
        l = 0x8000 + (idx % 0x8000)
        print(f"  word ${tgt:04X} found at ${((b+0x80)<<16)|l:06X} (context: {data[max(0,idx-4):idx+6].hex(' ')})")
        idx += 1

# Also check $81:D2C3 table (State 2), $81:D30F table (State 4), $81:D33A table (State 6), $81:D37A table (State 8)!
for name, start, cnt in [("$81D2C3 (st2: 4 ptrs)", 0x81D2C3, 4),
                         ("$81D30F (st4: 4 ptrs)", 0x81D30F, 4),
                         ("$81D33A (st6: 16 ptrs)", 0x81D33A, 16),
                         ("$81D37A (st8: 4 ptrs)", 0x81D37A, 4),
                         ("$81D3A1 (pal/prio attr)", 0x81D3A1, 4)]:
    o = rom.to_offset(start)
    ws = [struct.unpack_from("<H", data, o + i*2)[0] for i in range(cnt)]
    print(f"{name}: {[f'${w:04X}' for w in ws]}")
