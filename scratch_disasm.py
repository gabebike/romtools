import sys
sys.path.insert(0, 'R:/Documents/Proyecto predeterminado/romtools')
import desensamblador_65816 as d

rom = d.SNESRom('R:/win/Smash Tennis (Europe).sfc')

# Disassemble routines from table BB40
routines = [
    ('carrera_BCAB', 0xBCAB),
    ('swing_A676', 0xA676),
    ('dive_A704', 0xA704),
    ('recover_A747', 0xA747),
    ('toss_BB6F', 0xBB6F)
]

for name, addr in routines:
    print('========================================')
    print('ROUTINE:', name, f'0x01:{addr:04X}')
    print('========================================')
    code = d.desensamblar_bloque(rom, 1, addr, count_inst=25, m_16=False, x_16=True)
    for line in code:
        print(line)
