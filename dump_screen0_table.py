import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from desensamblador_65816 import SNESRom

rom = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")

print("=== Screen 0 Sub-state Table at $02:81AE ===")
for i in range(8):
    target = rom.leer_u16(2, 0x81AE + i * 2)
    print(f"  Screen 0 Sub-state {i*2:02X} -> 0x{target:04X}")
