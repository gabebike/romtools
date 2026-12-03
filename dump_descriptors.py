import sys
from pathlib import Path
import struct

sys.path.insert(0, str(Path(__file__).parent))
from desensamblador_65816 import SNESRom

rom = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")

print("=== Dispatch table at $01:9F8C ===")
for i in range(28):
    addr = 0x9F8C + i * 2
    target = rom.leer_u16(1, addr)
    print(f"Index {i:02d} (0x{i:02X}): offset 0x{addr:04X} -> target 0x{target:04X}")

print("\n=== Reading descriptors from $01:9FC4 ===")
curr = 0x9FC4
for idx in range(16):
    b = [rom.leer_u8(1, curr + j) for j in range(10)]
    num_tiles = b[0] | (b[1] << 8)
    ox = struct.unpack("<h", bytes(b[2:4]))[0]
    oy = struct.unpack("<h", bytes(b[4:6]))[0]
    flags = b[6] | (b[7] << 8)
    tile_id = b[8]
    attr = b[9]
    print(f"Desc {idx:02d} at 0x{curr:04X}: tiles={num_tiles} ox={ox} oy={oy} flags=0x{flags:04X} tile=0x{tile_id:02X} (VRAM 0x{0x0400 + tile_id:04X}) attr=0x{attr:02X} (pal {(attr>>1)&7})")
    curr += 10
