import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, r"R:\Documents\Proyecto predeterminado\romtools")
import exporta_sprites as ES

CPP = Path(r"R:\Documents\Mesen2\LuaScriptData\vram_diff")
FR = 2749
vram = np.frombuffer((CPP / f"vram_f{FR:05d}.bin").read_bytes(), dtype=np.uint8)

def print_tile(t_id):
    t = ES.tile(vram, t_id)
    print(f"\n--- Tile 0x{t_id:04X} ---")
    for y in range(8):
        row = "".join("." if t[y, x] == 0 else str(t[y, x]) for x in range(8))
        print(f" {y}: {row}")

for tid in [0x480, 0x481, 0x488, 0x489, 0x48A, 0x48B, 0x48C, 0x48E, 0x490, 0x492, 0x493]:
    print_tile(tid)
