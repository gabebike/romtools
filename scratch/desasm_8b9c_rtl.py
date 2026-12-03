rom_path = r'R:\win\Smash Tennis (Europe).sfc'
with open(rom_path, 'rb') as f:
    rom = f.read()

# $80:8B9C
addr = 0x000B9C
chunk = rom[addr : addr + 96]
print("Opcodes de $80:8B9C:")
for idx, b in enumerate(chunk):
    if idx % 16 == 0:
        print(f"\n{addr + idx:06X}: ", end="")
    print(f"{b:02X} ", end="")
    if b == 0x6B: # RTL
        print(" <- RTL")
        break
print()
