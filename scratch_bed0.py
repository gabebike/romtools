import sys
sys.path.insert(0, 'R:/Documents/Proyecto predeterminado/romtools')
import desensamblador_65816 as d

rom = d.SNESRom('R:/win/Smash Tennis (Europe).sfc')

lines = d.desensamblar_bloque(rom, 1, 0xBED0, count_inst=40)
for l in lines:
    print(l)
