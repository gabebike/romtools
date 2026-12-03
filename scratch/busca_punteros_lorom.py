rom_path = r'R:\win\Smash Tennis (Europe).sfc'
with open(rom_path, 'rb') as f:
    rom = f.read()

import struct

addrs = [0xC477, 0xC568, 0xC617, 0xC6D7, 0xC783, 0xC7A9, 0xC7F8, 0xC846]
for a in addrs:
    target = struct.pack('<H', a)
    pos = 0
    found = []
    while True:
        idx = rom.find(target, pos)
        if idx == -1:
            break
        # Calcular banco y direccion SNES
        bank = idx // 0x8000
        snes_addr = 0x8000 + (idx % 0x8000)
        found.append(f'0x{idx:06X} (${bank:02X}:{snes_addr:04X})')
        pos = idx + 1
    print(f'Puntero 0x{a:04X} (${a:04X}): {found}')
