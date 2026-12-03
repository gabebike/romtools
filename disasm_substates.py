import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from desensamblador_65816 import SNESRom, desensamblar_bloque

rom = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")

for target, name in [(0xBF68, "Sub-state 0x02"), (0xC027, "Sub-state 0x04"), (0xC162, "Sub-state 0x06"), (0xC3B8, "Sub-state 0x08")]:
    print(f"\n=== {name} at Bank 01 Addr 0x{target:04X} ===")
    for l in desensamblar_bloque(rom, 1, target, 20):
        print(l)
