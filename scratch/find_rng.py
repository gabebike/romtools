rom = open(r"R:\win\Smash Tennis (Europe).sfc", "rb").read()

# Let's search for instructions:
# ADC/EOR on a seed variable
# Typically:
# LDA seed
# ASL A
# ADC/EOR polynomial
# STA seed
print("Buscando patrones de RNG en ROM:")
for i in range(len(rom) - 10):
    # Pattern: ASL A (0x0A), BCC (0x90), EOR immediate (0x49)
    if rom[i] == 0x0A and rom[i+1] == 0x90 and rom[i+3] == 0x49:
        bank = i // 0x8000
        addr = 0x8000 + (i % 0x8000)
        eor_val = rom[i+4] | (rom[i+5] << 8) if i+5 < len(rom) else rom[i+4]
        print(f"  LFSR patrón 1 en offset 0x{i:05X} -> ${bank:02X}:{addr:04X} (EOR #{hex(eor_val)})")
    # Pattern: LSR A (0x4A), BCC (0x90), EOR immediate (0x49)
    elif rom[i] == 0x4A and rom[i+1] == 0x90 and rom[i+3] == 0x49:
        bank = i // 0x8000
        addr = 0x8000 + (i % 0x8000)
        eor_val = rom[i+4] | (rom[i+5] << 8) if i+5 < len(rom) else rom[i+4]
        print(f"  LFSR patrón 2 en offset 0x{i:05X} -> ${bank:02X}:{addr:04X} (EOR #{hex(eor_val)})")
