with open("R:/win/smash.sfc", "rb") as f:
    rom = f.read()

# Look for STA $210E (8D 0E 21) or STA $210D (8D 0D 21)
# or STZ $210E, etc.
for i in range(len(rom)-3):
    if rom[i:i+3] == b"\x8D\x0E\x21":
        bank = i // 0x8000
        addr = 0x8000 + (i % 0x8000)
        print(f"STA $210E at ${bank:02X}:${addr:04X} (offset 0x{i:X})")
    elif rom[i:i+3] == b"\x8D\x0D\x21":
        bank = i // 0x8000
        addr = 0x8000 + (i % 0x8000)
        print(f"STA $210D at ${bank:02X}:${addr:04X} (offset 0x{i:X})")
