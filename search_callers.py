with open("R:/win/smash.sfc", "rb") as f:
    rom = f.read()

# Search JSR $C3F7 (20 F7 C3) and JSL $01C3F7 (22 F7 C3 01)
for i in range(len(rom)-3):
    if rom[i:i+3] == b"\x20\xF7\xC3":
        bank = (i // 0x8000)
        addr = 0x8000 + (i % 0x8000)
        print(f"JSR $C3F7 found at ${bank:02X}:${addr:04X} (file offset 0x{i:X})")
    elif rom[i:i+4] == b"\x22\xF7\xC3\x01":
        bank = (i // 0x8000)
        addr = 0x8000 + (i % 0x8000)
        print(f"JSL $01C3F7 found at ${bank:02X}:${addr:04X} (file offset 0x{i:X})")
