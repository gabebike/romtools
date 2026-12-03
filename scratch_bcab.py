import sys
sys.path.insert(0, 'R:/Documents/Proyecto predeterminado/romtools')
import desensamblador_65816 as d

rom = d.SNESRom('R:/win/Smash Tennis (Europe).sfc')

# Disassemble 60 instructions of FUN_81bcab
lines = d.desensamblar_bloque(rom, 1, 0xBCAB, count_inst=60)
for l in lines:
    print(l)
