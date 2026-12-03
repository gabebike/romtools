rom_path = r'R:\win\Smash Tennis (Europe).sfc'
with open(rom_path, 'rb') as f:
    rom = f.read()

import re
matches = [m.start() for m in re.finditer(b'\x8D\x1E\x14', rom)]
print(f'Matches STA $141E: {[hex(m) for m in matches]}')
for m in matches:
    ctx = rom[m - 10 : m + 20]
    print(f'At {m:06X}: ' + ' '.join(f'{b:02X}' for b in ctx))
