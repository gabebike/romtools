import struct
from pathlib import Path

wram_path = Path(r"R:\Documents\Mesen2\LuaScriptData\fisica\wram.bin")
data = wram_path.read_bytes()
paso = 4 + 8192

# Frame 2755 y 2756
for i in range(len(data) // paso):
    off = i * paso
    fr = struct.unpack_from("<I", data, off)[0]
    if fr in (2755, 2756):
        w = data[off + 4 : off + 4 + 8192]
        vx_bytes = w[0x141E : 0x1420]
        vy_bytes = w[0x1422 : 0x1424]
        vz_bytes = w[0x1426 : 0x1428]
        vx = struct.unpack_from("<h", w, 0x141E)[0]
        vy = struct.unpack_from("<h", w, 0x1422)[0]
        vz = struct.unpack_from("<h", w, 0x1426)[0]
        print(f"Frame {fr}: Vx={vx:+5d} (0x{vx_bytes[1]:02X}{vx_bytes[0]:02X}), "
              f"Vy={vy:+5d} (0x{vy_bytes[1]:02X}{vy_bytes[0]:02X}), "
              f"Vz={vz:+5d} (0x{vz_bytes[1]:02X}{vz_bytes[0]:02X})")
