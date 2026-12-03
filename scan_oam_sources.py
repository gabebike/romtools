import os, struct
import numpy as np
from PIL import Image
from pathlib import Path

# 1) Check what tiles are in sheet_resort_pal8.png at different rows/tile IDs
# Wait: how is sheet_resort_pal8.png organized? Let's check which script generated it!
# Let's also scan anim_jug/oam.bin for ALL OAM slot/tile ranges!
p_anim = Path(r"R:\Documents\Mesen2\LuaScriptData\anim_jug\oam.bin")
if p_anim.exists():
    sz = p_anim.stat().st_size
    print("anim_jug oam.bin size:", sz, "frames approx:", sz // 544, "mod:", sz % 544)
    # Inspect header or record size from anim_jug.lua if present
p_fis2 = Path(r"R:\Documents\Mesen2\LuaScriptData\fisica2\oam.bin")
if p_fis2.exists():
    sz2 = p_fis2.stat().st_size
    print("fisica2 oam.bin size:", sz2, "frames approx:", sz2 // 544, "mod:", sz2 % 544)

# Also check vram_diff/oam_f02750.bin
p_vd = Path(r"R:\Documents\Mesen2\LuaScriptData\vram_diff\oam_f02750.bin")
if p_vd.exists():
    data = p_vd.read_bytes()
    print("vram_diff oam_f02750.bin len:", len(data))
    low, high = data[:512], data[512:544]
    for i in range(128):
        xl, y, t, a = low[i*4:i*4+4]
        hb = high[i >> 2]
        sh = (i & 3) * 2
        x = xl | (((hb >> sh) & 1) << 8)
        if x >= 256: x -= 512
        szb = (hb >> (sh + 1)) & 1
        if y < 224 or y >= 240:
            if y >= 240: y -= 256
            print(f"  slot {i:3d}: pos=({x:4d},{y:4d}) tile=0x{t:02X}({t:3d}) page={a&1} pal={(a>>1)&7} prio={(a>>4)&3} fh={(a>>6)&1} fv={(a>>7)&1} sz={szb}")
