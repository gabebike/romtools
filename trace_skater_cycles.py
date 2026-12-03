import struct
from pathlib import Path

JUG = Path(r"R:\Documents\Mesen2\LuaScriptData\anim_jug")
data = (JUG / "oam.bin").read_bytes()
rec = 548
n = len(data) // rec

# Check ALL frames 12500..24200 looking specifically at slot 112 & 113 ANY value (even hidden y=224 or offscreen)
last_state = None
for idx in range(n):
    off = idx * rec
    frame = struct.unpack_from("<I", data, off)[0]
    if not (12650 <= frame <= 24150): continue
    o = data[off+4 : off+548]
    high = o[512:544]
    i = 113
    xl, y, t, a = o[i*4 : i*4+4]
    hb = high[i >> 2]
    sh = (i & 3) * 2
    x = xl | (((hb >> sh) & 1) << 8)
    if x >= 256: x -= 512
    vis = not (224 <= y < 240)
    if last_state != vis:
        print(f"Transition vis={vis} at f={frame:5d}: slot113=({x},{y},t={t},a=0x{a:02X})")
        last_state = vis
print("Done checking 12650..24150")
