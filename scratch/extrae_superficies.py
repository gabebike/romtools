import re

rom_path = r'R:\win\Smash Tennis (Europe).sfc'
with open(rom_path, 'rb') as f:
    rom = f.read()

m166 = [m.start() for m in re.finditer(b'\x8D\x66\x01', rom)]
m168 = [m.start() for m in re.finditer(b'\x8D\x68\x01', rom)]
print('Matches STA $0166:', [f'0x{m:06X}' for m in m166])
print('Matches STA $0168:', [f'0x{m:06X}' for m in m168])

for m in m166:
    print(f'Contexto 0x{m:06X}: ' + ' '.join(f'{b:02X}' for b in rom[m-24:m+24]))
