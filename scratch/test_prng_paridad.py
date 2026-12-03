import struct
from pathlib import Path

wram_path = Path(r"R:\Documents\Mesen2\LuaScriptData\fisica\wram.bin")
data_w = wram_path.read_bytes()
paso_w = 4 + 8192
n = len(data_w) // paso_w

print("=" * 70)
print("TEST DE PARIDAD DETERMINISTA: PRNG DE SMASH TENNIS ($00:8B0B..$00:8B14)")
print("=" * 70)

# Frame 0 seed
seed_sim = struct.unpack_from("<H", data_w, 4 + 0xC0)[0]
fallos = 0

print(f"{'Frame':>5} | {'Sim Seed':>10} | {'WRAM Seed':>10} | {'Estado':>12}")
print("-" * 70)

for fr in range(n):
    off_w = fr * paso_w + 4
    w_seed = struct.unpack_from("<H", data_w, off_w + 0xC0)[0]
    
    ok = (seed_sim == w_seed)
    if not ok:
        fallos += 1
    
    if fr <= 10 or fr >= n - 5 or not ok:
        estado = "OK (BIT A BIT)" if ok else f"DIFF={abs(seed_sim - w_seed)}"
        print(f"{fr:5d} | 0x{seed_sim:04X} ({seed_sim:5d}) | 0x{w_seed:04X} ({w_seed:5d}) | {estado}")
    
    # Tick PRNG: Seed = (Seed * 5 + 1) & 0xFFFF
    seed_sim = (seed_sim * 5 + 1) & 0xFFFF

print("-" * 70)
print(f"Total frames evaluados: {n}")
print(f"Fallos: {fallos}")
if fallos == 0:
    print("PARIDAD 100.0% BIT A BIT EN LOS 1200 FRAMES DEL PRNG DE SNES!")
