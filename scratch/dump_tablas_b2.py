rom_path = r'R:\win\Smash Tennis (Europe).sfc'
with open(rom_path, 'rb') as f:
    rom = f.read()

# Tablas $B277 y $B2A7 en banco 01 (offset 0x00B277 y 0x00B2A7)
chunk77 = rom[0x00B277 : 0x00B277 + 48]
chunkA7 = rom[0x00B2A7 : 0x00B2A7 + 48]

print("=== TABLA $B277 ===")
for i in range(0, len(chunk77), 2):
    val = chunk77[i] | (chunk77[i+1] << 8)
    print(f"Index {i//2:2d}: {val:5d} (0x{val:04X})")

print("\n=== TABLA $B2A7 ===")
for i in range(0, len(chunkA7), 2):
    val = chunkA7[i] | (chunkA7[i+1] << 8)
    print(f"Index {i//2:2d}: {val:5d} (0x{val:04X})")
