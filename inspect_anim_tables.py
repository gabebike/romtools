import sys
from pathlib import Path
import struct

sys.path.insert(0, str(Path(__file__).parent))
from desensamblador_65816 import SNESRom, desensamblar_bloque

rom = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")

def dump_ptrs(label, bank, addr, count):
    print(f"=== {label} at Bank {bank:02X} Addr 0x{addr:04X} ===")
    ptrs = []
    for i in range(count):
        target = rom.leer_u16(bank, addr + i * 2)
        ptrs.append(target)
        print(f"  Step {i*2:02X} -> 0x{target:04X}")
    return ptrs

festejo_ptrs = dump_ptrs("Festejo sub-states", 1, 0xA919, 8)
derrota_ptrs = dump_ptrs("Derrota sub-states", 1, 0xA975, 8)
caido_ptrs = dump_ptrs("Caido sub-states", 1, 0xA787, 8)
buceo_ptrs = dump_ptrs("Buceo sub-states", 1, 0xA713, 8)

for p in festejo_ptrs[:4]:
    print(f"\n--- Code at 0x{p:04X} ---")
    for l in desensamblar_bloque(rom, 1, p, 15):
        print(l)
