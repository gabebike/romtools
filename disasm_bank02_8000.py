import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from desensamblador_65816 import SNESRom, desensamblar_bloque

rom = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")

print("=== Disassembly of $02:8000 to $02:8060 ===")
for l in desensamblar_bloque(rom, 2, 0x8000, 30):
    print(l)
