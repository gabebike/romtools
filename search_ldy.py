# Search where Y is initialized in Bank 01
with open("R:/win/smash.sfc", "rb") as f:
    rom = f.read()

# LDY #$xxxx is A0 xx xx
# LDX #$xxxx is A2 xx xx
for i in range(0x8000, 0x10000):
    if rom[i] == 0xA0: # LDY #imm
        val = rom[i+1] | (rom[i+2] << 8)
        if val in [0x0000, 0x0040, 0x0060, 0x0080, 0x0100, 0x0200, 0x0050]:
            bank = 1
            addr = 0x8000 + (i % 0x8000)
            print(f"LDY #${val:04X} at $01:{addr:04X}")
