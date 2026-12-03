import sys

# Read ROM
with open("R:/win/smash.sfc", "rb") as f:
    rom = f.read()

# Lorom: Bank $01 -> offset in file
# For LoROM: bank B, offset A -> (B * 0x8000) + (A - 0x8000)
def snes_to_pc(bank, addr):
    return (bank * 0x8000) + (addr - 0x8000)

pc = snes_to_pc(0x01, 0xC3E0)
print(f"File offset for $01:C3E0: 0x{pc:X}")
data = rom[pc:pc+0x80]
print("Bytes: " + " ".join(f"{b:02X}" for b in data))
