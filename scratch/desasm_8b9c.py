rom_path = r'R:\win\Smash Tennis (Europe).sfc'
with open(rom_path, 'rb') as f:
    rom = f.read()

addr = 0x000B9C
chunk = rom[addr : addr + 48]
print('=== BYTES EN $80:8B9C ===')
print(' '.join(f'{b:02X}' for b in chunk))
