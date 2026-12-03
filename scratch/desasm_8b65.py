rom_path = r'R:\win\Smash Tennis (Europe).sfc'
with open(rom_path, 'rb') as f:
    rom = f.read()

# $80:8B65 está en el banco 00 (o banco 80 mirror de 00)
# Offset en ROM = 0x008B65 - 0x8000 = 0x000B65
addr_rom = 0x000B65
chunk = rom[addr_rom : addr_rom + 48]
print('=== BYTES EN $80:8B65 ===')
print(' '.join(f'{b:02X}' for b in chunk))
