from pathlib import Path

rom_path = Path(r"R:\win\Smash Tennis (Europe).sfc")
rom_data = rom_path.read_bytes()

# LoROM mapping:
# Bank $01: offset in file: (0x01 * 0x8000) - 0x8000 = 0
# Wait, LoROM: bank B address $8000..$FFFF -> offset = (B * 0x8000) + (addr - 0x8000)
# Bank $01: $996A -> offset = (1 * 0x8000) + (0x996A - 0x8000) = 0x8000 + 0x196A = 0x996A!
# Wait, check if there's a 512-byte header:
header_offset = len(rom_data) % 0x8000
print(f"ROM size: {len(rom_data)}, header offset: {header_offset}")

def pc_offset(bank, addr):
    return header_offset + (bank * 0x8000) + (addr - 0x8000)

offset = pc_offset(1, 0x996A)
bytes_slice = rom_data[offset:offset+100]
print(f"Bytes at $01:996A (offset {hex(offset)}): {bytes_slice.hex(' ')}")
