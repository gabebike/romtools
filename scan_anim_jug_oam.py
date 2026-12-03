import struct
from pathlib import Path
from collections import Counter, defaultdict

p_oam = Path(r"R:\Documents\Mesen2\LuaScriptData\anim_jug\oam.bin")
data = p_oam.read_bytes()
print("oam.bin size:", len(data))

# Check record stride (544 vs 548)
rec = 548
n = len(data) // rec
f0, f1, flast = struct.unpack_from("<I", data, 0)[0], struct.unpack_from("<I", data, rec)[0], struct.unpack_from("<I", data, (n-1)*rec)[0]
print(f"n={n}, f0={f0}, f1={f1}, flast={flast}")

# Track all visible slots and their tile ranges / Y ranges
slot_tiles = defaultdict(set)
slot_frames = defaultdict(list)
interesting_frames = []

for idx in range(n):
    off = idx * rec
    frame = struct.unpack_from("<I", data, off)[0]
    o = data[off+4 : off+548]
    high = o[512:544]
    row_interesting = []
    for i in range(128):
        xl, y, t, a = o[i*4 : i*4+4]
        hb = high[i >> 2]
        sh = (i & 3) * 2
        x = xl | (((hb >> sh) & 1) << 8)
        if x >= 256: x -= 512
        sz = (hb >> (sh + 1)) & 1
        # check if visible (not hidden at 224..239)
        if not (224 <= y < 240):
            slot_tiles[i].add((t, a & 1, (a >> 1) & 7, sz))
            if i not in range(16, 23) and i not in range(40, 42) and i not in range(56, 61) and i not in range(64, 67) and i not in range(80, 88) and i != 127:
                if len(slot_frames[i]) < 5:
                    slot_frames[i].append((frame, x, y, t, (a>>1)&7, sz, (a>>6)&1, (a>>7)&1))
                row_interesting.append((i, x, y, t, (a>>1)&7, sz, (a>>6)&1, (a>>7)&1))
    if row_interesting and (len(interesting_frames) < 40 or any(r[0] >= 88 or (r[0] < 16) for r in row_interesting)):
        if len(interesting_frames) < 100:
            interesting_frames.append((frame, row_interesting))

print("\n=== ALL VISIBLE SLOTS USED IN 30,000 FRAMES OF ANIM_JUG ===")
for s in sorted(slot_tiles):
    sample = slot_frames.get(s, [])
    ts = sorted({x[0] for x in slot_tiles[s]})
    pals = sorted({x[2] for x in slot_tiles[s]})
    szs = sorted({x[3] for x in slot_tiles[s]})
    print(f"slot {s:3d}: {len(slot_tiles[s]):3d} combos, tiles=[0x{min(ts):02X}..0x{max(ts):02X}], pals={pals}, sz={szs}, sample={sample[:2]}")

print("\n=== FIRST 30 INTERESTING FRAMES ===")
for fr, items in interesting_frames[:30]:
    print(f"Frame {fr}: {items}")
