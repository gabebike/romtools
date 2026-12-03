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

ind1, pal1, pri1 = exp.lee_capa_mundo_512(vram, ppu, 0, 0, 0)
col1 = c555[pal1 * 16 + ind1]
rgb1 = pr.c555_a_rgb(col1)

# save BG1 top 128
im1 = Image.fromarray(rgb1[:128, :])
im1.save(r"R:\Documents\Proyecto predeterminado\romtools\salida\bg1_playa_top128.png")
im1.save(r"C:\Users\gab3\.gemini\antigravity\brain\6e724ae1-b315-4bae-b609-3ede6b69822e\bg1_playa_top128.png")
print("Saved bg1_playa_top128.png")
