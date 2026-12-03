rom = open(r"R:\win\Smash Tennis (Europe).sfc", "rb").read()

print("Buscando patrón LCG (ASL; ASL; ADC) en ROM:")
for i in range(len(rom) - 10):
    if rom[i] == 0x0A and rom[i+1] == 0x0A: # ASL A; ASL A
        # Check if followed by ADC (0x65, 0x69, 0x6D, 0x71)
        if rom[i+2] in (0x65, 0x69, 0x6D, 0x71):
            bank = i // 0x8000
            addr = 0x8000 + (i % 0x8000)
            print(f"  LCG candidato en offset 0x{i:05X} -> ${bank:02X}:{addr:04X} (op: 0x{rom[i+2]:02X})")
