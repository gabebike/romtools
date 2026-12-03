import numpy as np
from pathlib import Path
import pista_reconstruye as pr
import exporta_todas_pistas_512 as exp

RUTA_PISTAS = Path(r"R:\Documents\Mesen2\LuaScriptData\spc_pistas")
vram = np.frombuffer((RUTA_PISTAS / "vram_k3_f4260.bin").read_bytes(), dtype=np.uint8)
ppu = pr.leer_ppu(RUTA_PISTAS / "ppu_k3.txt")

ind2, pal2, pri2 = exp.lee_capa_mundo_512(vram, ppu, 1, 0, 0)
print("Unique values of ind2 in row 60:", np.unique(ind2[60, :]))
# Let's count how many 0s and 15s
for val in np.unique(ind2[60, :]):
    print(f"  val={val}: count={np.sum(ind2[60, :] == val)}")
