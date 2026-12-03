import sys
from pathlib import Path
import numpy as np
from PIL import Image

sys.path.insert(0, r"R:\Documents\Proyecto predeterminado\romtools")
import exporta_sprites as ES

CPP = Path(r"R:\Documents\Mesen2\LuaScriptData\vram_diff")
SAL = Path(r"R:\Documents\Proyecto predeterminado\romtools\extraidos")
FR = 2749

vram = np.frombuffer((CPP / f"vram_f{FR:05d}.bin").read_bytes(), dtype=np.uint8)
cg = ES.cgram(FR)

# Inspect descriptors tiles:
# 0x48C, 0x48D, 0x48E, 0x48F, 0x490, 0x491, 0x492, 0x493, 0x4EA
tiles_to_inspect = [0x480, 0x481, 0x482, 0x483, 0x488, 0x489, 0x48A, 0x48B, 0x48C, 0x48D, 0x48E, 0x48F, 0x490, 0x491, 0x492, 0x493, 0x4EA]

for t_id in tiles_to_inspect:
    for pal in [8, 9, 10, 11]:
        im = ES.render(vram, cg, t_id, pal)
        non_zero = np.count_nonzero(im[:, :, 3])
        if non_zero > 0:
            p_out = SAL / f"tile_{t_id:04X}_pal{pal}.png"
            Image.fromarray(im).resize((64, 64), Image.NEAREST).save(p_out)
            print(f"Tile 0x{t_id:04X} pal {pal}: {non_zero} opaque px -> saved to {p_out.name}")
