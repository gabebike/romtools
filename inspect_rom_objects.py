with open("R:/win/smash.sfc", "rb") as f:
    rom = f.read()

# Bank 1 in LoROM is offset 0x8000 to 0xFFFF in file
# Address 0x01:9F8C corresponds to file offset 0x9F8C
offset = 0x9F8C
print("=== Pointers at 0x01:9F8C ===")
pointers = []
for i in range(32):
    p = rom[offset + i*2] | (rom[offset + i*2 + 1] << 8)
    pointers.append(p)
    print(f"  [{i:2d}]: 0x{p:04X}")

# Let's see what descriptors they point to
for i, p in enumerate(pointers):
    if 0x8000 <= p < 0x10000:
        desc_bytes = rom[p : p + 16]
        hex_str = " ".join(f"{b:02X}" for b in desc_bytes)
        print(f"Desc {i:2d} @ 0x{p:04X}: {hex_str}")
