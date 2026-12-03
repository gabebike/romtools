rom_data = open(r"R:\win\Smash Tennis (Europe).sfc", "rb").read()

def find_bytes(pattern, name):
    print(f"Buscando {name} ({pattern.hex(' ')}) en ROM:")
    idx = rom_data.find(pattern)
    while idx != -1:
        # Calculate bank and addr for LoROM
        bank = idx // 0x8000
        addr = 0x8000 + (idx % 0x8000)
        print(f"  Encontrado en offset 0x{idx:05X} -> ${bank:02X}:{addr:04X}")
        idx = rom_data.find(pattern, idx+1)

find_bytes(bytes([0x8D, 0xC2, 0x14]), "STA $14C2")
find_bytes(bytes([0x9C, 0xC2, 0x14]), "STZ $14C2")
find_bytes(bytes([0xAD, 0xC2, 0x14]), "LDA $14C2")
