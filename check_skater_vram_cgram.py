import struct
from pathlib import Path
import numpy as np

JUG = Path(r"R:\Documents\Mesen2\LuaScriptData\anim_jug")
SPC = Path(r"R:\Documents\Mesen2\LuaScriptData\spc_pistas")

# Compare VRAM tiles 0x89..0xD0 across vram_f02150, vram_f17150, and spc_pistas vram_k0
v_k0 = sorted(SPC.glob("vram_k0*.bin"))[0].read_bytes()
v_2150 = (JUG / "vram_f02150.bin").read_bytes()
v_17150 = (JUG / "vram_f17150.bin").read_bytes()
v_23150 = (JUG / "vram_f23150.bin").read_bytes()

print("VRAM file lengths:", len(v_k0), len(v_2150), len(v_17150), len(v_23150))
diffs_0 = [t for t in range(0x400, 0x500) if v_k0[t*32:(t+1)*32] != v_17150[t*32:(t+1)*32]]
diffs_1 = [t for t in range(0x400, 0x500) if v_2150[t*32:(t+1)*32] != v_17150[t*32:(t+1)*32]]
diffs_2 = [t for t in range(0x400, 0x500) if v_2150[t*32:(t+1)*32] != v_23150[t*32:(t+1)*32]]
print("Diffs k0 vs f17150 in 0x400..0x4FF (obj tiles 0..255):", [f"0x{t-0x400:02X}" for t in diffs_0])
print("Diffs f2150 vs f17150 in 0x400..0x4FF:", [f"0x{t-0x400:02X}" for t in diffs_1])
print("Diffs f2150 vs f23150 in 0x400..0x4FF:", [f"0x{t-0x400:02X}" for t in diffs_2])

# Check CGRAM palette 8..15 in spc_pistas k0 vs anim_jug frame 17603 vs frame 23700
def print_pal(name, cg_bytes, cg_pal):
    arr = np.frombuffer(cg_bytes, dtype="<u2")
    cols = []
    for c in range(16):
        c15 = int(arr[cg_pal * 16 + c])
        r = min(255, ((c15 & 31) << 3) + ((c15 & 31) << 3) // 31)
        g = min(255, (((c15 >> 5) & 31) << 3) + (((c15 >> 5) & 31) << 3) // 31)
        b = min(255, (((c15 >> 10) & 31) << 3) + (((c15 >> 10) & 31) << 3) // 31)
        cols.append((r, g, b))
    print(f"{name} CGRAM[{cg_pal}]: {cols}")

cg_k0 = (SPC / "cgram_k0.bin").read_bytes()
# Notice anim_jug/cgram.bin has 30000 * 516 or 512 bytes: check stride!
cg_all = (JUG / "cgram.bin")
sz = cg_all.stat().st_size
stride = sz // 30000
print("cgram.bin size:", sz, "stride:", stride)
with open(cg_all, "rb") as f:
    for tgt in (17498, 17603, 17643, 23560, 23700):
        idx = tgt - 2150
        f.seek(idx * stride)
        rec = f.read(stride)
        if stride == 516:
            fr, cg = struct.unpack_from("<I", rec, 0)[0], rec[4:]
        else:
            fr, cg = tgt, rec
        print_pal(f"f{fr} (pal0)", cg, 8)
        print_pal(f"f{fr} (pal2)", cg, 10)

print_pal("spc_k0 (pal0)", cg_k0, 8)
print_pal("spc_k0 (pal2)", cg_k0, 10)
