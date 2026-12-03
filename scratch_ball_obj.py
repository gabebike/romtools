import sys
sys.path.insert(0, 'R:/Documents/Proyecto predeterminado/romtools')
import desensamblador_65816 as d

rom = d.SNESRom('R:/win/Smash Tennis (Europe).sfc')

print('=== Desensamblado de $01:92FF ===')
for line in d.desensamblar_bloque(rom, 1, 0x92FF, count_inst=25):
    print(line)

print('\n=== Desensamblado de $01:9DDC ===')
for line in d.desensamblar_bloque(rom, 1, 0x9DDC, count_inst=30):
    print(line)

print('\n=== Tabla $9F8C en ROM ===')
pc = rom.snes_to_pc(1, 0x9F8C)
print(rom.data[pc:pc+64].hex(' '))
