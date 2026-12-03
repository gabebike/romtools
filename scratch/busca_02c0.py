rom_path = r'R:\win\Smash Tennis (Europe).sfc'
with open(rom_path, 'rb') as f:
    rom = f.read()

import re
matches = [m.start() for m in re.finditer(b'\xC0\x02', rom[0x00996A : 0x00A000])]
print(f'Matches para $02C0: {[hex(0x01996A + m) for m in matches]}')
for m in matches:
    addr = 0x01996A + m
    ctx = rom[addr - 4 : addr + 6]
    print(f'At {addr:06X}: ' + ' '.join(f'{b:02X}' for b in ctx))
