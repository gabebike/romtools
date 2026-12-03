import numpy as np
from pathlib import Path
import pista_reconstruye as pr
import exporta_todas_pistas_512 as exp

RUTA_PISTAS = Path(r"R:\Documents\Mesen2\LuaScriptData\spc_pistas")
vram = np.frombuffer((RUTA_PISTAS / "vram_k3_f4260.bin").read_bytes(), dtype=np.uint8)
ppu = pr.leer_ppu(RUTA_PISTAS / "ppu_k3.txt")

ind1, pal1, pri1 = exp.lee_capa_mundo_512(vram, ppu, 0, 0, 0)
ind2, pal2, pri2 = exp.lee_capa_mundo_512(vram, ppu, 1, 0, 0)

print("Row 70:")
print("  BG1 pri1 unique:", np.unique(pri1[70, :]))
print("  BG2 pri2 unique:", np.unique(pri2[70, :]))
print("  BG1 ind1 unique:", np.unique(ind1[70, :]))
print("  BG2 ind2 unique:", np.unique(ind2[70, :]))
