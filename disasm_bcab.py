import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from desensamblador_65816 import SNESRom, desensamblar_bloque

rom = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")

print("=== Carrera libre at Bank 01 Addr $BCAB ===")
for l in desensamblar_bloque(rom, 1, 0xBCAB, 45):
    print(l)
