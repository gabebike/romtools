rom_path = r'R:\win\Smash Tennis (Europe).sfc'
with open(rom_path, 'rb') as f:
    rom = f.read()

import struct

# Busquemos los punteros 0x4477, 0x4568, 0x4617, 0x46D7, etc. en el banco 01
addrs = [0x4477, 0x4568, 0x4617, 0x46D7, 0x4783, 0x47A9, 0x47D1, 0x47F8, 0x481F, 0x4846]
for a in addrs:
    target = struct.pack('<H', a)
    pos = 0
    found = []
    while True:
        idx = rom.find(target, pos)
        if idx == -1:
            break
        found.append(f'0x{idx:06X}')
        pos = idx + 1
    print(f'Puntero 0x{a:04X} encontrado en: {found}')
