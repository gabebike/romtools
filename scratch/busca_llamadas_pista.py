# -*- coding: utf-8 -*-
import sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snes import SNESRom
r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
rom = r.data

def pc_to_snes(pc):
    bank = pc // 0x8000
    addr = 0x8000 + (pc % 0x8000)
    return bank, addr

objetivos = {
    "C140": 0x02C140, "C168": 0x02C168, "C1E3": 0x02C1E3,
    "C376": 0x02C376, "C384": 0x02C384, "C3A2": 0x02C3A2,
    "DD68": 0x02DD68, "DD78": 0x02DD78, "BE42": 0x02BE42,
    "EF21": 0x00EF21, "EF29": 0x00EF29, "F155": 0x02F155,
}
# JSR abs = 20 lo hi; JSL long = 22 lo hi bank; JMP abs = 4C; JML = 5C
for nombre, addr in objetivos.items():
    bank = (addr >> 16) & 0xFF
    a16 = addr & 0xFFFF
    patrones = [
        ("JSR", bytes([0x20, a16 & 0xFF, a16 >> 8])),
        ("JMP", bytes([0x4C, a16 & 0xFF, a16 >> 8])),
        ("JSL", bytes([0x22, a16 & 0xFF, a16 >> 8, bank])),
        ("JML", bytes([0x5C, a16 & 0xFF, a16 >> 8, bank])),
    ]
    print(f"=== {nombre} ${addr:06X} ===")
    for tipo, pat in patrones:
        pos = 0
        while True:
            i = rom.find(pat, pos)
            if i < 0:
                break
            b, a = pc_to_snes(i)
            print(f"  {tipo} desde ${b:02X}:{a:04X}")
            pos = i + 1