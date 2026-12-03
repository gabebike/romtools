import struct
from pathlib import Path

JUG = Path(r"R:\Documents\Mesen2\LuaScriptData\anim_jug")
data = (JUG / "oam.bin").read_bytes()
rec = 548
n = len(data) // rec

# Check frames around 17490..17740 every frame when pose or Y changes, AND check 12747..13250, 23465..23860!
for name, f0, f1 in [("A_17495_17735", 17495, 17735), ("B_23465_23730", 23465, 23730), ("C_23825_23975", 23825, 23975)]:
    print(f"=== {name} ===")
    prev_t = None
    for idx in range(n):
        off = idx * rec
        frame = struct.unpack_from("<I", data, off)[0]
        if not (f0 <= frame <= f1):
            continue
        o = data[off+4 : off+548]
        high = o[512:544]
        act = []
        for i in range(110, 120):
            xl, y, t, a = o[i*4 : i*4+4]
            hb = high[i >> 2]
            sh = (i & 3) * 2
            x = xl | (((hb >> sh) & 1) << 8)
            if x >= 256: x -= 512
            sz = (hb >> (sh + 1)) & 1
            if not (224 <= y < 240):
                if y >= 240: y -= 256
                act.append((i, x, y, t, (a>>1)&7, sz, (a>>6)&1, (a>>7)&1))
        # estimate pan_y from slot 64 (judge left y=105 at pan_y=0)
        jly = o[64*4 + 1]
        if jly >= 240: jly -= 256
        cur_t = tuple((s, t, pal, sz, fh, fv) for (s, x, y, t, pal, sz, fh, fv) in act)
        if cur_t != prev_t:
            print(f"  f={frame:5d} jly={jly:3d} pan_y_est={jly-105:+3d}: {act}")
            prev_t = cur_t
