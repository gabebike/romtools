import sys, struct
sys.path.insert(0, r"R:\Documents\Proyecto predeterminado\romtools")
from snes import SNESRom
from disasm import disasm_range

ROM = r"R:\win\Smash Tennis (Europe).sfc"
rom = SNESRom(ROM)
data = rom.data

# In $81:88A1:
# Descriptor starts at +0: count (word), then per sprite 8 bytes: dx (s16), dy (s16), size (u16: 0 or !=0), tile_attr (u16).
# Wait: look at tile_attr word in $81:88A1: LDA $0006,X / ORA $44 / STA $0500,Y (which sets tile byte and attr byte!)
# For OAM slot 112..116, tiles seen were:
# 0x89, 0x8B, 0x8D, 0x93, 0x98, 0x99, 0x9F, 0xA8, 0xCA, 0xCC
# And pals 0 or 2 (attr bits = pal<<1 -> 0x00, 0x04, or with prio 2 -> 0x20, 0x24)!
# Notice in $81:88A1, $0500+2 is tile (low byte) and $0500+3 is attr (high byte), so word is (attr << 8) | tile.
# Wait: $44 holds prio/pal/flip! Let's disassemble around ALL callers of JSL $8188A1 in $81/$82/$83 to see which routine sets $C2 for slot 112 (0x70) or calls for background gimmicks!

# Slot 112 in $C2: 112 = 0x70! Multiply by 4 = 0x01C0 ($0500 + $01C0 = $06C0).
# Let's search ROM for #$0070, #$01C0, or inspect context before every JSL $8188A1 caller!
callers = []
idx = 0
while True:
    idx = data.find(b"\x22\xA1\x88\x81", idx)
    if idx < 0:
        break
    callers.append(idx)
    idx += 1

print(f"Checking {len(callers)} callers of $81:88A1:")
for off in callers:
    bank = off // 0x8000
    lo = 0x8000 + (off % 0x8000)
    snes = ((bank + 0x80) << 16) | lo
    # disassemble ~25 instructions BEFORE and 5 after
    start = max(0, off - 60)
    # Wait: let's look at raw hex + disasm from 60 bytes before (scanning forward slightly imprecise without knowing exact entry, so also print hex)
    ctx_bytes = data[max(0, off-24):off+4]
    print(f"  ${snes:06X} (file 0x{off:06X}): pre={ctx_bytes.hex(' ')}")

# Search for LDA #$0070 / LDY #$0070 / LDX / etc. or constants 0x70 = 112, 0x01C0
for pat, name in [(b"\xA9\x70\x00", "LDA #$0070"), (b"\xA2\x70\x00", "LDX #$0070"), (b"\xA0\x70\x00", "LDY #$0070"), (b"\xA9\xC0\x01", "LDA #$01C0"), (b"\xA9\x70\x85\xC2", "LDA #$70 / STA $C2")]:
    p = 0
    hits = []
    while True:
        p = data.find(pat, p)
        if p < 0: break
        b = p // 0x8000
        l = 0x8000 + (p % 0x8000)
        hits.append(f"${((b+0x80)<<16)|l:06X}")
        p += 1
    if hits:
        print(f"Pattern {name}: {hits[:20]}")

# Also check what tile+attr words appear in descriptors!
# Descriptor entry: 8 bytes: dx(2), dy(2), sz(2: 0 or 1 or 0xFFFF?), word(tile | attr<<8)
# Let's search for sequences with tile 0xCC, 0xCA, 0xA6, 0xA8 (from sample: 166=0xA6, 198=0xC6, 204=0xCC, 137=0x89, 147=0x93)
# Look for tile 0xCC (204) paired with attr 0x24 or 0x04 or 0x20 or 0x00 in step 8
print("\nSearching for sprite descriptors containing tiles 0xA6 / 0xC6 / 0xCC / 0x99:")
for i in range(0, len(data) - 16):
    # Match count word 1..8, then dx in [-64, 64], dy in [-64, 64], sz in {0, 1}, tile
    cnt = struct.unpack_from("<H", data, i)[0]
    if 1 <= cnt <= 10 and i + 2 + cnt * 8 <= len(data):
        ok = True
        tiles = []
        for k in range(cnt):
            dx, dy, sz, ta = struct.unpack_from("<hhHH", data, i + 2 + k * 8)
            if not (-64 <= dx <= 64 and -64 <= dy <= 64 and sz in (0, 1)):
                ok = False
                break
            tiles.append((dx, dy, sz, ta & 0xFF, ta >> 8))
        if ok:
            tset = {x[3] for x in tiles}
            if tset & {0xA6, 0xC6, 0xCC, 0xCA, 0x89, 0x93, 0x99, 0x8B}:
                b = i // 0x8000
                l = 0x8000 + (i % 0x8000)
                print(f"  DESC @ ${((b+0x80)<<16)|l:06X} (cnt={cnt}): {tiles}")
