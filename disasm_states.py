import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from desensamblador_65816 import SNESRom, desensamblar_bloque

rom = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")

def dis(name, addr, n=25):
    print(f"=== {name} at Bank 01 Addr 0x{addr:04X} ===")
    for l in desensamblar_bloque(rom, 1, addr, n):
        print(l)

dis("Festejo 0x1C", 0xA8F6, 25)
dis("Derrota 0x1E", 0xA952, 25)
dis("Swing 0x0A", 0xA676, 25)
dis("Follow-Through 0x0C", 0xA6BD, 25)
dis("Buceo 0x0E", 0xA704, 25)
dis("Recuperacion 0x10", 0xA747, 25)
dis("Caido 0x1A", 0xA764, 25)
