rom_path = r'R:\win\Smash Tennis (Europe).sfc'
with open(rom_path, 'rb') as f:
    rom = f.read()

addr = 0x0093E0
chunk = rom[addr : addr + 80]
for idx, b in enumerate(chunk):
    if idx % 16 == 0:
        print(f"\n{0x0193E0 + idx:06X}: ", end="")
    print(f"{b:02X} ", end="")
print()
