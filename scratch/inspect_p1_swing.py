import struct
from pathlib import Path

wram_path = Path(r"R:\Documents\Mesen2\LuaScriptData\fisica\wram.bin")
data_w = wram_path.read_bytes()
paso_w = 4 + 8192
n = len(data_w) // paso_w

print(f"{'Frame':>5} | {'P1 State':>8} | {'P1 Anim':>8} | {'P1 X,Y':>10} | {'Ball X,Y,Z':>16} | {'Ball Vx,Vy,Vz':>20}")
print("-" * 80)

for i in range(n):
    off_w = i * paso_w
    fr = struct.unpack_from("<I", data_w, off_w)[0]
    w = data_w[off_w + 4 : off_w + 4 + 8192]
    p1_state = struct.unpack_from("<H", w, 0x1002)[0]
    if p1_state == 0x000A: # Swing durante rally
        anim = struct.unpack_from("<H", w, 0x1006)[0]
        px, py = w[0x102B], w[0x102F]
        bx, by, bz = w[0x142B], w[0x142F], w[0x1433]
        vx = struct.unpack_from("<h", w, 0x141E)[0]
        vy = struct.unpack_from("<h", w, 0x1422)[0]
        vz = struct.unpack_from("<h", w, 0x1426)[0]
        print(f"{fr:>5} | 0x{p1_state:04X}   | 0x{anim:04X}   | ({px:>3},{py:>3})  | ({bx:>3},{by:>3},{bz:>3})    | ({vx:>5},{vy:>5},{vz:>5})")
