import sys
sys.path.insert(0, 'R:/Documents/Proyecto predeterminado/romtools')
import desensamblador_65816 as d

rom = d.SNESRom('R:/win/Smash Tennis (Europe).sfc')

def dis(bank, addr, count):
    lines = d.desensamblar_bloque(rom, bank, addr, count_inst=count)
    return '\n'.join(''.join(line) if isinstance(line, list) else str(line) for line in lines)

# Check jump table at BB7B for toss
print('Table at 0xBB7B:')
pc = rom.snes_to_pc(1, 0xBB7B)
print(rom.data[pc:pc+20].hex(' '))

# Check table at A787 for recover
print('Table at 0xA787:')
pc = rom.snes_to_pc(1, 0xA787)
print(rom.data[pc:pc+20].hex(' '))
