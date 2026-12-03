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
ind2, pal2, pri2 = exp.lee_capa_mundo_512(vram, ppu, 1, 0, 0)

col1 = c555[pal1 * 16 + ind1]
rgb1 = pr.c555_a_rgb(col1).astype(np.float32)

col2 = c555[pal2 * 16 + ind2]
rgb2 = pr.c555_a_rgb(col2).astype(np.float32)

# Where ind2 != 0: Color math: (rgb1 + rgb2) / 2 (halve result)
# Where ind2 == 0: rgb1
m2 = (ind2 != 0)[:, :, None]
comp = np.where(m2, (rgb1 + rgb2) / 2.0, rgb1).astype(np.uint8)

im = Image.fromarray(comp[:128, :])
im.save(r"R:\Documents\Proyecto predeterminado\romtools\salida\playa_swimmers_colormath.png")
im.save(r"C:\Users\gab3\.gemini\antigravity\brain\6e724ae1-b315-4bae-b609-3ede6b69822e\playa_swimmers_colormath.png")
print("Saved playa_swimmers_colormath.png")
