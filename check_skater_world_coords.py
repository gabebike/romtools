import struct
from pathlib import Path

JUG = Path(r"R:\Documents\Mesen2\LuaScriptData\anim_jug")
data = (JUG / "oam.bin").read_bytes()
rec = 548

def read_slot(o, i):
    high = o[512:544]
    xl, y, t, a = o[i*4 : i*4+4]
    hb = high[i >> 2]
    sh = (i & 3) * 2
    x = xl | (((hb >> sh) & 1) << 8)
    if x >= 256: x -= 512
    sz = (hb >> (sh + 1)) & 1
    if y >= 240: y -= 256
    return x, y, t, a

# Check when left judge (slot 64) is visible (world x = -6 at pan_x=0! Wait: slot 64 x=-6 at pan_x=0!)
# Remember in vram_diff f02750: slot 64 x=-6, y=105 at pan=(0,0)!
for fr in (12747, 13009, 13185, 17496, 17557, 17595, 17603, 17723, 23467, 23518, 23559, 23636, 23700, 23837, 23965):
    idx = fr - 2150
    o = data[idx*rec+4 : idx*rec+548]
    s64 = read_slot(o, 64)
    s60 = read_slot(o, 60)
    s112 = read_slot(o, 112)
    s113 = read_slot(o, 113)
    # Estimate pan_x from slot 64 (at pan_x=0, s64_x=-6) if s64_y != 224, else from slot 60 (s60_x=252 at pan_x=0)
    pan_x = (s64[0] + 6) if s64[1] < 224 else (s60[0] - 252)
    pan_y = (s64[1] - 105) if s64[1] < 224 else (s60[1] - 65)
    sk_x = s112[0] if s112[1] < 224 else s113[0]
    world_sk_x = sk_x - pan_x
    print(f"f={fr:5d}: pan=({pan_x:+3d},{pan_y:+3d}) s64={s64[:2]} s112_y={s112[1]:3d} s113_y={s113[1]:3d} scr_x={sk_x:4d} world_x={world_sk_x:4d}")
