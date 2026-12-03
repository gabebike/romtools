import numpy as np
from PIL import Image
from pathlib import Path
import pista_reconstruye as pr
import exporta_todas_pistas_512 as exp

RUTA_PISTAS = Path(r"R:\Documents\Mesen2\LuaScriptData\spc_pistas")
SALIDA = Path(r"R:\Documents\Proyecto predeterminado\romtools\salida")

def export_bg2_raw(k, name):
    vram_cands = sorted(RUTA_PISTAS.glob(f"vram_k{k}_f*.bin"))
    if not vram_cands:
        vram_cands = sorted(RUTA_PISTAS.glob(f"vram_k{k}b_f*.bin"))
    vram = np.frombuffer(vram_cands[0].read_bytes(), dtype=np.uint8)
    cgram = (RUTA_PISTAS / f"cgram_k{k}.bin").read_bytes()
    ppu = pr.leer_ppu(RUTA_PISTAS / f"ppu_k{k}.txt")
    c555 = pr.cgram_a_555(cgram)

    # Decode BG2 directly without offset
    ind2, pal2, pri2 = exp.lee_capa_mundo_512(vram, ppu, 1, 0, 0)
    col = c555[pal2 * 16 + ind2]
    # transparent if ind2 == 0
    rgb = pr.c555_a_rgb(col)
    # alpha mask:
    rgba = np.zeros((512, 512, 4), dtype=np.uint8)
    rgba[:, :, :3] = rgb
    rgba[:, :, 3] = np.where(ind2 != 0, 255, 0)
    
    out_file = SALIDA / f"raw_bg2_{name}.png"
    Image.fromarray(rgba).save(out_file)
    print(f"Saved {out_file.name}")

for k, name in [(0, "resort"), (1, "lodge"), (3, "playa"), (4, "montana")]:
    export_bg2_raw(k, name)
