rom_path = r'R:\win\Smash Tennis (Europe).sfc'
with open(rom_path, 'rb') as f:
    rom = f.read()

# 1. Rutina de steering en $81:B1D3 (offset 0x00B1D3)
addr_steer = 0x00B1D3
chunk_steer = rom[addr_steer : addr_steer + 128]
print("=== BYTES EN $81:B1D3 (Steering D-Pad) ===")
for idx, b in enumerate(chunk_steer):
    if idx % 16 == 0:
        print(f"\n{0x01B1D3 + idx:06X}: ", end="")
    print(f"{b:02X} ", end="")
print()

# 2. Rutina de división en $80:8D0D (offset 0x000D0D)
addr_div = 0x000D0D
chunk_div = rom[addr_div : addr_div + 64]
print("\n=== BYTES EN $80:8D0D (División Hardware SNES) ===")
for idx, b in enumerate(chunk_div):
    if idx % 16 == 0:
        print(f"\n{0x008D0D + idx:06X}: ", end="")
    print(f"{b:02X} ", end="")
print()
