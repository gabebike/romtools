import sys
import struct
from pathlib import Path
import numpy as np

sys.stdout.reconfigure(encoding='utf-8')

wram_path = Path(r"R:\Documents\Mesen2\LuaScriptData\fisica\wram.bin")
data = wram_path.read_bytes()
paso = 4 + 8192
n = len(data) // paso
print(f"Frames en wram.bin: {n}")

frames = []
v166 = []
v168 = []

for i in range(n):
    off = i * paso
    fr = struct.unpack_from("<I", data, off)[0]
    # WRAM $0000..$1FFF está en data[off+4 : off+4+8192]
    # $0166 y $0168
    f_h = data[off + 4 + 0x0166]
    r_v = data[off + 4 + 0x0168]
    frames.append(fr)
    v166.append(f_h)
    v168.append(r_v)

print(f"Frame inicial {frames[0]}: $0166 = 0x{v166[0]:02X} ({v166[0]}), $0168 = 0x{v168[0]:02X} ({v168[0]})")
print(f"Frame medio   {frames[n//2]}: $0166 = 0x{v166[n//2]:02X} ({v166[n//2]}), $0168 = 0x{v168[n//2]:02X} ({v168[n//2]})")
print(f"Frame final   {frames[-1]}: $0166 = 0x{v166[-1]:02X} ({v166[-1]}), $0168 = 0x{v168[-1]:02X} ({v168[-1]})")

# Ver si cambia o qué valores toma
unique_166 = set(v166)
unique_168 = set(v168)
print(f"Valores únicos $0166: {[hex(x) for x in unique_166]}")
print(f"Valores únicos $0168: {[hex(x) for x in unique_168]}")
