import sys
import struct
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')

wram_path = Path(r"R:\Documents\Mesen2\LuaScriptData\fisica\wram.bin")
data = wram_path.read_bytes()
paso = 4 + 8192

def get_s16(frame_bytes, addr):
    return struct.unpack_from("<h", frame_bytes, addr)[0]

def get_u8(frame_bytes, addr):
    return frame_bytes[addr]

print("Frame |   Z (px) |  Z_raw |     Vz |     Vx |     Vy | $5E (G) | $56")
print("-" * 65)

# Buscar frames 2750..2760
for i in range(len(data) // paso):
    off = i * paso
    fr = struct.unpack_from("<I", data, off)[0]
    if 2750 <= fr <= 2762:
        w = data[off + 4 : off + 4 + 8192]
        bz_int = get_u8(w, 0x1433)
        bz_sub = get_u8(w, 0x1432)
        bz_raw = (bz_int << 8) | bz_sub
        bz = bz_int + bz_sub / 256.0
        
        vx = get_s16(w, 0x141E)
        vy = get_s16(w, 0x1422)
        vz = get_s16(w, 0x1426)
        g = get_u8(w, 0x005E)
        f56 = get_u8(w, 0x0056)
        
        print(f"{fr:5d} | {bz:8.3f} | 0x{bz_raw:04X} | {vz:+6d} | {vx:+6d} | {vy:+6d} |    {g:3d}  |  {f56:2d}")
