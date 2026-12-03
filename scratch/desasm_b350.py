rom_path = r'R:\win\Smash Tennis (Europe).sfc'
with open(rom_path, 'rb') as f:
    rom = f.read()

addr = 0x00B350
chunk = rom[addr : addr + 160]
for idx, b in enumerate(chunk):
    if idx % 16 == 0:
        print(f"\n{0x01B350 + idx:06X}: ", end="")
    print(f"{b:02X} ", end="")
print()
