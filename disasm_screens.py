import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from desensamblador_65816 import SNESRom, desensamblar_bloque

rom = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")

print("=== Screen 0 at $02:819C ===")
for l in desensamblar_bloque(rom, 2, 0x819C, 25):
    print(l)

print("\n=== Screen 2 Sub-state Table at $02:8018 ===")
for i in range(8):
    target = rom.leer_u16(2, 0x8018 + i * 2)
    print(f"  Sub-state {i*2:02X} -> 0x{target:04X}")

print("\n=== Screen 2 Sub-state 0 at $02:8020 ===")
for l in desensamblar_bloque(rom, 2, 0x8020, 25):
    print(l)
