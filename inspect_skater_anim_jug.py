import struct
from pathlib import Path
from collections import defaultdict

JUG = Path(r"R:\Documents\Mesen2\LuaScriptData\anim_jug")
data = (JUG / "oam.bin").read_bytes()
rec = 548
n = len(data) // rec

hits = []
for idx in range(n):
    off = idx * rec
    frame = struct.unpack_from("<I", data, off)[0]
    o = data[off+4 : off+548]
    high = o[512:544]
    act = []
    # Check ALL slots >= 88 except 104, 105, 127 (and check 0..15 just in case)
    for i in list(range(0, 16)) + list(range(88, 127)):
        if i in (8, 9, 104, 105):
            continue
        xl, y, t, a = o[i*4 : i*4+4]
        hb = high[i >> 2]
        sh = (i & 3) * 2
        x = xl | (((hb >> sh) & 1) << 8)
        if x >= 256: x -= 512
        sz = (hb >> (sh + 1)) & 1
        if not (224 <= y < 240):
            if y >= 240: y -= 256
            act.append((i, x, y, t, a & 1, (a>>1)&7, (a>>4)&3, sz, (a>>6)&1, (a>>7)&1))
    if act:
        hits.append((frame, act))

print(f"Total frames with slots 0..15 / 88..126: {len(hits)}")
if hits:
    intervals = []
    cs = ce = hits[0][0]
    for f, _ in hits[1:]:
        if f <= ce + 2:
            ce = f
        else:
            intervals.append((cs, ce))
            cs = ce = f
    intervals.append((cs, ce))
    print("Intervals:", intervals)

# Inspect ALL unique poses (grouped by (slot, tile, page, pal, sz, fh, fv) and relative offsets)
poses = {}
pose_frames = defaultdict(list)
for f, act in hits:
    # anchor on slot 112 or first slot
    ax, ay = act[0][1], act[0][2]
    sig = tuple((s, x - ax, y - ay, t, pg, pal, sz, fh, fv) for (s, x, y, t, pg, pal, prio, sz, fh, fv) in act)
    if sig not in poses:
        poses[sig] = (f, act)
    pose_frames[sig].append(f)

print(f"\nUnique exact metasprite layouts: {len(poses)}")
# Also group ignoring relative offsets (just tile set + pal + fh)
tile_combos = defaultdict(list)
for sig, (f0, act) in poses.items():
    key = tuple((t, pg, pal, sz, fh, fv) for (s, dx, dy, t, pg, pal, sz, fh, fv) in sig)
    tile_combos[key].append((f0, len(pose_frames[sig]), act))

print(f"Unique tile combinations: {len(tile_combos)}")
for idx_k, (key, entries) in enumerate(sorted(tile_combos.items(), key=lambda kv: kv[1][0][0])):
    f0, cnt_frames, act0 = entries[0]
    tot = sum(e[1] for e in entries)
    print(f"[{idx_k:2d}] f0={f0:5d} tot_frames={tot:4d} subvariants={len(entries)}: {act0}")

# Print frame-by-frame transition in the longest interval around 17496..17700 and any other interval
print("\n=== Detailed timeline for intervals ===")
for cs, ce in intervals:
    print(f"\n--- Interval {cs}..{ce} (len={ce-cs+1}) ---")
    prev_t = None
    shown = 0
    for f, act in hits:
        if cs <= f <= ce:
            cur_t = tuple((s, x - act[0][1], y - act[0][2], t, pal, sz, fh, fv) for (s, x, y, t, pg, pal, prio, sz, fh, fv) in act)
            if cur_t != prev_t or f % 30 == 0:
                print(f"  f={f:5d}: {act}")
                prev_t = cur_t
                shown += 1
                if shown > 80:
                    print("  ... (more)")
                    break
