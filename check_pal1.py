import numpy as np
from pathlib import Path
import pista_reconstruye as pr
import exporta_todas_pistas_512 as exp

RUTA_PISTAS = Path(r"R:\Documents\Mesen2\LuaScriptData\spc_pistas")
vram = np.frombuffer((RUTA_PISTAS / "vram_k3_f4260.bin").read_bytes(), dtype=np.uint8)
ppu = pr.leer_ppu(RUTA_PISTAS / "ppu_k3.txt")
cgram = (RUTA_PISTAS / "cgram_k3.bin").read_bytes()
c555 = pr.cgram_a_555(cgram)

ind1, pal1, pri1 = exp.lee_capa_mundo_512(vram, ppu, 0, 0, 0)
for y in range(80, 110, 5):
    print(f"Row {y}: pal1={np.unique(pal1[y, :])}")
