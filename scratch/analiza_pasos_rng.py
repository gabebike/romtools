import struct
from pathlib import Path

wram_path = Path(r"R:\Documents\Mesen2\LuaScriptData\fisica\wram.bin")
data_w = wram_path.read_bytes()
paso_w = 4 + 8192
n = len(data_w) // paso_w

seeds = []
for fr in range(n):
    off_w = fr * paso_w + 4
    w_seed = struct.unpack_from("<H", data_w, off_w + 0xC0)[0]
    seeds.append(w_seed)

# Let's inspect where seeds[fr+1] == (seeds[fr] * 5 + 1) & 0xFFFF
# or how many times it was called per frame!
steps_per_frame = []
for fr in range(n - 1):
    s0 = seeds[fr]
    s1 = seeds[fr + 1]
    # simulate how many calls to LCG:
    cur = s0
    found_calls = None
    for calls in range(10):
        if cur == s1:
            found_calls = calls
            break
        cur = (cur * 5 + 1) & 0xFFFF
    steps_per_frame.append(found_calls)

print("Distribución de llamadas a PRNG por frame:")
from collections import Counter
c = Counter(steps_per_frame)
for k, v in sorted(c.items(), key=lambda x: (x[0] is None, x[0])):
    print(f"  {k} llamadas por frame -> {v} frames")

# Show where it didn't call 1 time:
anomalies = [(fr, steps_per_frame[fr]) for fr in range(len(steps_per_frame)) if steps_per_frame[fr] != 1][:20]
print(f"Primeras anomalías (!= 1 llamada): {anomalies}")
