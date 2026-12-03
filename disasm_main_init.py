import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from desensamblador_65816 import SNESRom, desensamblar_bloque

rom = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")

print("=== Main loop initialization at $00:8077 ====")
for l in desensamblar_bloque(rom, 0, 0x8077, 45):
    print(l)
