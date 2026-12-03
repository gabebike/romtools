import sys
import struct
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')

wram_path = Path(r"R:\Documents\Mesen2\LuaScriptData\fisica\wram.bin")
data = wram_path.read_bytes()
paso = 4 + 8192
n = len(data) // paso

print(f"Analizando {n} frames...")

def get_s16(frame_bytes, addr):
    val = struct.unpack_from("<h", frame_bytes, addr)[0]
    return val

def get_u16(frame_bytes, addr):
    val = struct.unpack_from("<H", frame_bytes, addr)[0]
    return val

def get_u8(frame_bytes, addr):
    return frame_bytes[addr]

botes = []
prev_vz = 0
prev_z = 0

for i in range(n):
    off = i * paso
    fr = struct.unpack_from("<I", data, off)[0]
    w = data[off + 4 : off + 4 + 8192]
    
    # Pelota en $142A..$1433
    bx = get_u8(w, 0x142B) + get_u8(w, 0x142A) / 256.0
    by = get_u8(w, 0x142F) + get_u8(w, 0x142E) / 256.0
    bz_int = get_u8(w, 0x1433)
    bz_sub = get_u8(w, 0x1432)
    bz = bz_int + bz_sub / 256.0
    
    vx = get_s16(w, 0x141E)
    vy = get_s16(w, 0x1422)
    vz = get_s16(w, 0x1426)
    
    # Bote: cuando Z llega a 0 y Vz pasa de negativo a positivo
    if prev_vz < 0 and vz > 0 and bz_int <= 1:
        botes.append({
            'frame': fr,
            'prev_vz': prev_vz,
            'vz': vz,
            'prev_vx': prev_vx,
            'vx': vx,
            'prev_vy': prev_vy,
            'vy': vy,
            'ratio_vz': vz / (-prev_vz) if prev_vz != 0 else 0,
            'ratio_vx': vx / prev_vx if prev_vx != 0 else 0,
            'ratio_vy': vy / prev_vy if prev_vy != 0 else 0,
        })
    
    prev_vz = vz
    prev_vx = vx
    prev_vy = vy
    prev_z = bz

print(f"Botes detectados en el rally: {len(botes)}")
for b in botes:
    print(f"Frame {b['frame']:5d}: Vz {b['prev_vz']:+5d} -> {b['vz']:+5d} (ratio {b['ratio_vz']:.4f} vs 179/256={179/256:.4f}) | "
          f"Vx {b['prev_vx']:+5d} -> {b['vx']:+5d} (ratio {b['ratio_vx']:.4f} vs 207/256={207/256:.4f}) | "
          f"Vy {b['prev_vy']:+5d} -> {b['vy']:+5d} (ratio {b['ratio_vy']:.4f} vs 207/256={207/256:.4f})")
