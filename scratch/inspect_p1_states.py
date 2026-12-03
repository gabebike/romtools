import struct
from pathlib import Path

wram_path = Path(r"R:\Documents\Mesen2\LuaScriptData\fisica\wram.bin")
data_w = wram_path.read_bytes()
paso_w = 4 + 8192
n = len(data_w) // paso_w

states_seen = {}
for i in range(n):
    off_w = i * paso_w
    fr = struct.unpack_from("<I", data_w, off_w)[0]
    w = data_w[off_w + 4 : off_w + 4 + 8192]
    # Check player 1 state at $1002
    p1_state = struct.unpack_from("<H", w, 0x1002)[0]
    states_seen[p1_state] = states_seen.get(p1_state, 0) + 1

print("Estados de P1 ($1002) observados en 1200 frames:")
for st, cnt in sorted(states_seen.items()):
    idx = st // 2
    # Table entry at $BB40 + st
    print(f"  Estado 0x{st:04X} (índice {idx:2d}) -> {cnt:4d} frames")
