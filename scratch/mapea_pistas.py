rom_path = r'R:\win\Smash Tennis (Europe).sfc'
with open(rom_path, 'rb') as f:
    rom = f.read()

# Las 8 rutinas de pista están alrededor de 0x014400..0x014900
# Busquemos los nombres o identificadores de pista
pistas = [
    ('0x014477', 0x014477, 0xCF, 0xB3),
    ('0x014568', 0x014568, 0xD4, 0xA6),
    ('0x014617', 0x014617, 0xCC, 0xAB),
    ('0x0146D7', 0x0146D7, 0xB3, 0x80),
    ('0x014783', 0x014783, 0xE6, 0xC0),
    ('0x0147A9', 0x0147A9, 0xD9, 0x99),
    ('0x0147F8', 0x0147F8, 0xD4, 0xAB),
    ('0x014846', 0x014846, 0xCC, 0xA6),
]

for label, addr, f_h, r_v in pistas:
    # Ver contexto anterior a la rutina
    ctx = rom[addr - 40 : addr]
    print(f"{label}: Friccion_H=${f_h:02X} ({f_h}/256={f_h/256:.4f}), Restitucion_V=${r_v:02X} ({r_v}/256={r_v/256:.4f})")
