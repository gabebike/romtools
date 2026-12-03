import numpy as np
from PIL import Image
from pathlib import Path
import pista_reconstruye as pr
import exporta_todas_pistas_512 as exp

RUTA_PISTAS = Path(r"R:\Documents\Mesen2\LuaScriptData\spc_pistas")
vram = np.frombuffer((RUTA_PISTAS / "vram_k3_f4260.bin").read_bytes(), dtype=np.uint8)
cgram = (RUTA_PISTAS / "cgram_k3.bin").read_bytes()
ppu = pr.leer_ppu(RUTA_PISTAS / "ppu_k3.txt")
c555 = pr.cgram_a_555(cgram)

ind2, pal2, pri2 = exp.lee_capa_mundo_512(vram, ppu, 1, 0, 0)
# Let's inspect where ind2 is non-zero in rows 60..100
for y in range(60, 100, 4):
    nonz = np.where(ind2[y, :] != 0)[0]
    if len(nonz) > 0:
        pals = np.unique(pal2[y, nonz])
        inds = np.unique(ind2[y, nonz])
        print(f"Row {y:2d}: {len(nonz)} non-zero px, palettes: {pals}, tile indices: {inds}")
        # print RGB colors for those palettes
        for p in pals:
            cols = [c555[p*16 + idx] for idx in inds[:5]]
            rgbs = pr.c555_a_rgb(np.array(cols))
            print(f"   Pal {p} colors: {list(map(tuple, rgbs))}")
