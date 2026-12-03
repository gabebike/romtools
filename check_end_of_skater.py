import struct
from pathlib import Path

JUG = Path(r"R:\Documents\Mesen2\LuaScriptData\anim_jug")
data = (JUG / "oam.bin").read_bytes()
rec = 548
n = len(data) // rec

# Check ALL frames 12745..13300, 17490..17820, 23460..24100 even when HIDDEN (y=224..239) OR check raw x, y of slot 112, 113!
for label, f0, f1 in [("12745..13260", 12990, 13260), ("17720..17800", 17720, 17780), ("24050..24080", 24050, 24075)]:
    print(f"=== RAW SLOTS 112..114 {label} ===")
    for idx in range(n):
        off = idx * rec
        frame = struct.unpack_from("<I", data, off)[0]
        if not (f0 <= frame <= f1): continue
        o = data[off+4 : off+548]
        high = o[512:544]
        row = []
        for i in (112, 113, 114):
            xl, y, t, a = o[i*4 : i*4+4]
            hb = high[i >> 2]
            sh = (i & 3) * 2
            x = xl | (((hb >> sh) & 1) << 8)
            if x >= 256: x -= 512
            sz = (hb >> (sh + 1)) & 1
            row.append((i, x, y, t, a))
        print(f"  f={frame:5d}: {row}")
