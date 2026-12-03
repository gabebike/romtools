wram = open(r"R:\Documents\Mesen2\LuaScriptData\fisica\wram.bin", "rb").read()
# Let's inspect wram size and dump $14C2
print("WRAM size:", len(wram))
# If wram.bin is a full 128KB dump:
# $7E:14C2 -> offset 0x14C2
if len(wram) >= 0x2000:
    val = wram[0x14C2]
    val16 = wram[0x14C2] | (wram[0x14C3] << 8)
    print(f"wram[0x14C2] = 0x{val:02X} (16-bit: 0x{val16:04X} = {val16})")
