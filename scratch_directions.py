import sys
sys.path.insert(0, 'R:/Documents/Proyecto predeterminado/romtools')
import desensamblador_65816 as d
import struct

rom = d.SNESRom('R:/win/Smash Tennis (Europe).sfc')

# Look around 0xBD00 - 0xC000 for 8-direction tables
for base in [0xBCB0, 0xBD20, 0xBF00, 0xBF60, 0xBF68, 0xBFA0]:
    pc = rom.snes_to_pc(1, base)
    bytes_data = rom.data[pc:pc+32]
    words = struct.unpack_from('<16h', bytes_data)
    print(f'Addr 0x01:{base:04X} -> hex: {bytes_data.hex(" ")}')
    print(f'     words: {words}')
