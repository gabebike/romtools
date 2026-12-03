import struct
from pathlib import Path

JUG = Path(r"R:\Documents\Mesen2\LuaScriptData\anim_jug")
data = (JUG / "oam.bin").read_bytes()
rec = 548
n = len(data) // rec

# Dump frames 17490..17730, and 23460..24060 cleanly
def dump_range(f_ini, f_fin):
    print(f"\n=== TIMELINE {f_ini}..{f_fin} ===")
    prev_sig = None
    for idx in range(n):
        off = idx * rec
        frame = struct.unpack_from("<I", data, off)[0]
        if not (f_ini <= frame <= f_fin):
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
                act.append((i, x, y, t, a & 1, (a>>1)&7, sz, (a>>6)&1, (a>>7)&1))
        # Also print ball (slot 40) and pan estimate from slot 64 (judge left y)
        jly = o[64*4 + 1]
        if jly >= 240: jly -= 256
        bx, by = o[40*4] | (((high[40>>2] >> ((40&3)*2)) & 1) << 8), o[40*4+1]
        if bx >= 256: bx -= 512
        sig = tuple((s, t, pal, sz, fh, fv) for (s, x, y, t, pg, pal, sz, fh, fv) in act)
        if sig != prev_sig or frame in (17556, 17594, 17595, 17602, 17603, 17643, 17700, 17720, 23467, 23559, 23682, 23837, 23845, 23965):
            print(f"  f={frame:5d} (jly={jly:3d} ball=({bx:3d},{by:3d})): {act}")
            prev_sig = sig

dump_range(12745, 13250)
dump_range(17494, 17775)
dump_range(23465, 24065)
