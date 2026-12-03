import struct
from pathlib import Path

wram_path = Path(r"R:\Documents\Mesen2\LuaScriptData\fisica\wram.bin")
data_w = wram_path.read_bytes()
paso_w = 4 + 8192
n = len(data_w) // paso_w

print(f"Buscando variables de semilla aleatoria (RNG) en Direct Page / WRAM inicial:")

# Analicemos la zona $0000..$0200 (Direct Page y registros de juego)
# Un RNG típico de SNES modifica 16 bits en cada llamada / frame de forma pseudoaleatoria
diffs_per_byte = {}
for i in range(100):
    off1 = i * paso_w + 4
    off2 = (i + 1) * paso_w + 4
    w1 = data_w[off1:off1+8192]
    w2 = data_w[off2:off2+8192]
    for a in range(0x00, 0x100): # Direct Page $00..$FF
        if w1[a] != w2[a]:
            diffs_per_byte[a] = diffs_per_byte.get(a, 0) + 1

# Top variables en DP que cambian casi en cada frame:
print("Top variables activas en Direct Page ($0000..$00FF):")
top_dp = sorted(diffs_per_byte.items(), key=lambda x: x[1], reverse=True)[:15]
for a, cnt in top_dp:
    # Ver los valores en los primeros 10 frames
    vals = [data_w[f * paso_w + 4 + a] for f in range(10)]
    print(f"  DP $7E:{a:02X} -> {cnt:3d} cambios. Primeros 10 vals: {vals}")
