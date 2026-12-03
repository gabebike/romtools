rom = open(r"R:\win\Smash Tennis (Europe).sfc", "rb").read()

def find_pattern(pat, name):
    print(f"Buscando {name} ({pat.hex(' ')}):")
    idx = rom.find(pat)
    while idx != -1:
        bank = idx // 0x8000
        addr = 0x8000 + (idx % 0x8000)
        print(f"  Encontrado en offset 0x{idx:05X} -> ${bank:02X}:{addr:04X}")
        idx = rom.find(pat, idx+1)

find_pattern(bytes([0x85, 0xC0]), "STA $C0 (Direct Page)")
find_pattern(bytes([0x8D, 0xC0, 0x00]), "STA $00C0 (Absolute)")
find_pattern(bytes([0xA5, 0xC0]), "LDA $C0 (Direct Page)")
find_pattern(bytes([0xAD, 0xC0, 0x00]), "LDA $00C0 (Absolute)")
