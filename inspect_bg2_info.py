import numpy as np
from PIL import Image
from pathlib import Path
import pista_reconstruye as pr

RUTA_PISTAS = Path(r"R:\Documents\Mesen2\LuaScriptData\spc_pistas")

def render_full_bg2(k, name):
    vram_cands = sorted(RUTA_PISTAS.glob(f"vram_k{k}_f*.bin"))
    if not vram_cands:
        vram_cands = sorted(RUTA_PISTAS.glob(f"vram_k{k}b_f*.bin"))
    vram = np.frombuffer(vram_cands[0].read_bytes(), dtype=np.uint8)
    cgram = (RUTA_PISTAS / f"cgram_k{k}.bin").read_bytes()
    ppu = pr.leer_ppu(RUTA_PISTAS / f"ppu_k{k}.txt")
    c555 = pr.cgram_a_555(cgram)
    
    # Render 512x512 BG2 with NO scroll offset
    # In SNES, BG2 map is at tilemapAddress * 2
    # Let's inspect BG2 parameters
    pref = "ppu.layers[1]."
    dir_mapa = int(ppu.get(pref + "tilemapAddress", 0)) * 2
    dir_chr = int(ppu.get(pref + "chrAddress", 0)) * 2
    print(f"{name} (k={k}): BG2 map at 0x{dir_mapa:04X}, chr at 0x{dir_chr:04X}")

for k, name in [(0, "resort"), (1, "lodge"), (3, "playa"), (4, "montana")]:
    render_full_bg2(k, name)
