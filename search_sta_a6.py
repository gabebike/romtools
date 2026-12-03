with open("R:/win/smash.sfc", "rb") as f:
    rom = f.read()

for i in range(len(rom)-2):
    # STA $A6 (85 A6)
    if rom[i] == 0x85 and rom[i+1] == 0xA6:
        bank = i // 0x8000
        addr = 0x8000 + (i % 0x8000)
        print(f"STA $A6 at ${bank:02X}:${addr:04X} (offset 0x{i:X})")
    elif rom[i] == 0x64 and rom[i+1] == 0xA6:
        bank = i // 0x8000
        addr = 0x8000 + (i % 0x8000)
        print(f"STZ $A6 at ${bank:02X}:${addr:04X} (offset 0x{i:X})")
    elif rom[i] == 0x8D and rom[i+1] == 0xA6 and rom[i+2] == 0x00:
        bank = i // 0x8000
        addr = 0x8000 + (i % 0x8000)
        print(f"STA $00A6 at ${bank:02X}:${addr:04X} (offset 0x{i:X})")
