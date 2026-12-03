from pathlib import Path
import numpy as np
from PIL import Image

CPP = Path(r"R:\Documents\Mesen2\LuaScriptData\spc_pistas")
SAL = Path(r"R:\Documents\Proyecto predeterminado\romtools\salida")

# Let's inspect vram_k0 (resort), vram_k1 (lodge), vram_k3 (beach)
def find_sprites_in_vram(k, name):
    v_cands = sorted(CPP.glob(f"vram_{k}_f*.bin"))
    if not v_cands:
        v_cands = sorted(CPP.glob(f"vram_{k}b_f*.bin"))
    vram = np.frombuffer(v_cands[0].read_bytes(), dtype=np.uint8)
    cgram = np.frombuffer((CPP / f"cgram_{k}.bin").read_bytes(), dtype="<u2")
    
    # Render all tiles in 0x400..0x7FF (sprite range) for palettes 0..7 (CGRAM 8..15)
    # Let's make an image with 64 columns and 16 rows of 8x8 tiles for each palette
    for pal_idx in range(8):
        cg_pal = 8 + pal_idx
        # palette colors
        pal_rgb = []
        for c in range(16):
            c15 = int(cgram[cg_pal * 16 + c])
            r = min(255, ((c15 & 31) << 3) + ((c15 & 31) << 3) // 31)
            g = min(255, (((c15 >> 5) & 31) << 3) + (((c15 >> 5) & 31) << 3) // 31)
            b = min(255, (((c15 >> 10) & 31) << 3) + (((c15 >> 10) & 31) << 3) // 31)
            pal_rgb.append((r, g, b))
        
        # 512 tiles from 0x400 to 0x5FF
        cols, rows = 32, 16
        sheet = np.zeros((rows * 8, cols * 8, 4), dtype=np.uint8)
        for t in range(512):
            idx = 0x400 + t
            off = idx * 32
            ty, tx = (t // cols) * 8, (t % cols) * 8
            for y in range(8):
                p0, p1 = vram[off + y * 2], vram[off + y * 2 + 1]
                p2, p3 = vram[off + 16 + y * 2], vram[off + 16 + y * 2 + 1]
                for x in range(8):
                    bit = 7 - x
                    c = (((p0 >> bit) & 1) | (((p1 >> bit) & 1) << 1)
                         | (((p2 >> bit) & 1) << 2) | (((p3 >> bit) & 1) << 3))
                    if c != 0:
                        sheet[ty + y, tx + x] = (*pal_rgb[c], 255)
        
        out_name = f"sheet_{name}_pal{cg_pal}.png"
        Image.fromarray(sheet).save(SAL / out_name)
    print(f"Generated sheets for {name}")

find_sprites_in_vram("k0", "resort")
find_sprites_in_vram("k1", "lodge")
find_sprites_in_vram("k3", "playa")
