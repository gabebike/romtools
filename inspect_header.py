import sys
from pathlib import Path
import struct

sys.path.insert(0, str(Path(__file__).parent))
from desensamblador_65816 import SNESRom, desensamblar_bloque

rom = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")

# In LoROM, internal header is at 0x007FC0 (or offset 0x7FC0 in file)
header_bytes = rom.data[0x7FC0:0x8000]
title = header_bytes[0:21].decode("ascii", errors="replace")
rom_type = header_bytes[21]
rom_size = header_bytes[22]
sram_size = header_bytes[23]
country = header_bytes[25]
checksum = struct.unpack_from("<H", header_bytes, 28)[0]
nmi_vector = struct.unpack_from("<H", header_bytes, 0x3A)[0]
reset_vector = struct.unpack_from("<H", header_bytes, 0x3C)[0]
irq_vector = struct.unpack_from("<H", header_bytes, 0x3E)[0]

print(f"Title: '{title}'")
print(f"ROM size code: 0x{rom_size:02X}, country: 0x{country:02X}")
print(f"NMI vector: 0x{nmi_vector:04X}, RESET vector: 0x{reset_vector:04X}, IRQ vector: 0x{irq_vector:04X}")

print(f"\n=== Code at RESET vector ($00:{reset_vector:04X}) ===")
for l in desensamblar_bloque(rom, 0, reset_vector, 30):
    print(l)
