import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from desensamblador_65816 import SNESRom

rom = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")

print("=== Screen State Dispatch Table at $02:800F ===")
for i in range(24):
    addr = 0x800F + i * 2
    w = rom.leer_u16(2, addr)
    print(f"Screen ID {i*2:02X} (index {i:02d}): offset 0x{addr:04X} -> routine 0x{w:04X}")
