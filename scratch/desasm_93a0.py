rom_path = r'R:\win\Smash Tennis (Europe).sfc'
with open(rom_path, 'rb') as f:
    rom = f.read()

addr = 0x0093A0
chunk = rom[addr : addr + 64]
for idx, b in enumerate(chunk):
    if idx % 16 == 0:
        print(f"\n{0x0193A0 + idx:06X}: ", end="")
    print(f"{b:02X} ", end="")
print()
