import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from desensamblador_65816 import SNESRom, desensamblar_bloque

rom = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")

print("=== Screen 0 Sub-state 08 at $02:86A7 ===")
for l in desensamblar_bloque(rom, 2, 0x86A7, 20):
    print(l)
