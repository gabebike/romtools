import struct
from pathlib import Path

wram_path = Path(r"R:\Documents\Mesen2\LuaScriptData\fisica\wram.bin")
data_w = wram_path.read_bytes()
paso_w = 4 + 8192
n = len(data_w) // paso_w

print(f"{'Frame':>5} | {'X ($2B)':>7} | {'Y ($2F)':>7} | {'Anim ($06)':>10} | {'Act ($00)':>10} | {'VelX ($1E)':>10} | {'VelY ($22)':>10}")
print("-" * 75)

for i in range(n):
    off_w = i * paso_w
    fr = struct.unpack_from("<I", data_w, off_w)[0]
    if 2640 <= fr <= 2700 and fr % 2 == 0:
        w = data_w[off_w + 4 : off_w + 4 + 8192]
        p_x = w[0x102B]
        p_y = w[0x102F]
        anim = struct.unpack_from("<H", w, 0x1006)[0]
        act = struct.unpack_from("<H", w, 0x1000)[0]
        vx = struct.unpack_from("<h", w, 0x101E)[0]
        vy = struct.unpack_from("<h", w, 0x1022)[0]
        print(f"{fr:>5} | {p_x:>7} | {p_y:>7} | 0x{anim:04X}     | 0x{act:04X}     | {vx:>10} | {vy:>10}")
