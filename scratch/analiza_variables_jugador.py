import struct
from pathlib import Path

wram_path = Path(r"R:\Documents\Mesen2\LuaScriptData\fisica\wram.bin")
data_w = wram_path.read_bytes()
paso_w = 4 + 8192
n = len(data_w) // paso_w

print(f"Inspeccionando variables del Jugador en WRAM:")
print(f"Total frames: {n}")

# Jugador 1: normalmente bloque $1000..$1090
# Jugador 2: normalmente bloque $1030 o $10A0
# Inspeccionemos qué offsets en $1000..$1100 cambian en cada frame
diff_counts = {}
for i in range(min(100, n - 1)):
    off1 = i * paso_w + 4
    off2 = (i + 1) * paso_w + 4
    w1 = data_w[off1:off1+8192]
    w2 = data_w[off2:off2+8192]
    for addr in range(0x1000, 0x1100):
        if w1[addr] != w2[addr]:
            diff_counts[addr] = diff_counts.get(addr, 0) + 1

# Imprimir las direcciones que más cambian
top_addrs = sorted(diff_counts.items(), key=lambda x: x[1], reverse=True)[:30]
print("Top direcciones WRAM activas en $1000..$1100:")
for addr, count in top_addrs:
    print(f"  $7E:{addr:04X} -> cambió en {count} frames")
