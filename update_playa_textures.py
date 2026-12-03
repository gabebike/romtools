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

h0 = int(ppu.get("ppu.layers[0].hscroll", 128))
v0 = int(ppu.get("ppu.layers[0].vscroll", 128))
h1 = int(ppu.get("ppu.layers[1].hscroll", 128))
v1 = int(ppu.get("ppu.layers[1].vscroll", 128))

# BG1 en coordenadas de mundo
ind1, pal1, pri1 = exp.lee_capa_mundo_512(vram, ppu, 0, 0, 0)
# BG2 con desfase HDMA
ind2, pal2, pri2 = exp.lee_capa_mundo_512(vram, ppu, 1, h1 - h0, 96 - v0)

col1 = c555[pal1 * 16 + ind1]
rgb1 = pr.c555_a_rgb(col1).astype(np.float32)

col2 = c555[pal2 * 16 + ind2]
rgb2 = pr.c555_a_rgb(col2).astype(np.float32)

comp = np.array(rgb1)
water_mask = (ind2 != 0) & (np.arange(512)[:, None] < 140)
comp[water_mask] = (rgb1[water_mask] + rgb2[water_mask]) / 2.0

res = comp.astype(np.uint8)
p_godot = Path(r"R:\Documents\Proyecto predeterminado\smash-tennis-godot\assets\fondos\pista_512_playa.png")
p_py = Path(r"R:\Documents\Proyecto predeterminado\smash-tennis-py\assets\fondos\pista_512_playa.png")
Image.fromarray(res).save(p_godot)
Image.fromarray(res).save(p_py)
print("Updated pista_512_playa.png in both Godot and Python!")
