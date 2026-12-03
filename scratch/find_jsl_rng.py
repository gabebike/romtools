rom = open(r"R:\win\Smash Tennis (Europe).sfc", "rb").read()

# JSL $80:8B0B -> 22 0b 8b 80 or 22 0b 8b 00
for b in (0x80, 0x00):
    pat = bytes([0x22, 0x0B, 0x8B, b])
    idx = rom.find(pat)
    while idx != -1:
        bank = idx // 0x8000
        addr = 0x8000 + (idx % 0x8000)
        print(f"JSL $8B0B en offset 0x{idx:05X} -> ${bank:02X}:{addr:04X}")
        idx = rom.find(pat, idx+1)
