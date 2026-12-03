import struct
from pathlib import Path

wram_path = Path(r"R:\Documents\Mesen2\LuaScriptData\fisica\wram.bin")
data_w = wram_path.read_bytes()
paso_w = 4 + 8192
n = len(data_w) // paso_w

print(f"{'Frame':>5} | {'$14C2':>6} | {'$141E(Vx)':>9} | {'$1422(Vy)':>9} | {'$1426(Vz)':>9} | {'Z':>6}")
print("-" * 55)

for i in range(n):
    off_w = i * paso_w
    fr = struct.unpack_from("<I", data_w, off_w)[0]
    if 2680 <= fr <= 2720:
        w = data_w[off_w + 4 : off_w + 4 + 8192]
        c2 = w[0x14C2]
        vx = struct.unpack_from("<h", w, 0x141E)[0]
        vy = struct.unpack_from("<h", w, 0x1422)[0]
        vz = struct.unpack_from("<h", w, 0x1426)[0]
        z_px = w[0x1433]
        z_sub = w[0x1432]
        print(f"{fr:>5} | 0x{c2:02X}   | {vx:>9} | {vy:>9} | {vz:>9} | {z_px}.{z_sub}")
