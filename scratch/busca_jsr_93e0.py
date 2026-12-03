rom_path = r'R:\win\Smash Tennis (Europe).sfc'
with open(rom_path, 'rb') as f:
    rom = f.read()

import re
matches = [m.start() for m in re.finditer(b'\x20\xE0\x93', rom)]
print(f'Matches JSR $93E0: {[hex(0x018000 + (m % 0x8000)) for m in matches]}')
for m in matches:
    print(f'At file offset 0x{m:06X}: ' + ' '.join(f'{b:02X}' for b in rom[m - 10 : m + 16]))
