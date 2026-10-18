# ver_fuente_llam.py - Muestra los tiles exactos que componen "FINAL SET"
# (mapa 0xD000 filas 22-23, cols 8-23) y sus vecinos, para deducir el
# almacenamiento de la fuente de llamada en la hoja 2bpp.
from pathlib import Path
import numpy as np

c = Path(r"K:\Documents\Mesen2\LuaScriptData\fuerza_llam9")
vram = (c / "vram_llam.bin").read_bytes()
V = np.frombuffer(vram, dtype=np.uint8)


def tile(idx):
    off = 0xA000 + idx * 16
    d = V[off:off + 16]
    m = np.zeros((8, 8), dtype=np.uint8)
    for y in range(8):
        lo, hi = d[y * 2], d[y * 2 + 1]
        for x in range(8):
            bit = 7 - x
            m[y, x] = ((lo >> bit) & 1) | (((hi >> bit) & 1) << 1)
    return m


fila22 = [124, 125, 174, 242, 243, 244, 245, 122, 0, 0, 221, 222, 176, 194, 195, 196]
fila23 = [159, 246, 247, 248, 249, 250, 251, 189, 252, 0, 227, 228, 204, 205, 206, 207]

# compone el texto de 128x16 y lo pinta
canvas = np.zeros((16, 128), dtype=np.uint8)
for col in range(16):
    canvas[0:8, col * 8:col * 8 + 8] = tile(fila22[col])
    canvas[8:16, col * 8:col * 8 + 8] = tile(fila23[col])

print("=== TEXTO COMPUESTO (1=blanco,3=sombra) ===")
for row in canvas:
    print("   " + "".join(".123"[v] for v in row))

# por columna: que tiles hay y que valores tienen (para ver slicing)
print("\n=== COL: tile_arriba / tile_abajo ===")
for col in range(16):
    ta, tb = fila22[col], fila23[col]
    print(f"col{col:2d} x={col*8:3d}: arriba={ta:3d} abajo={tb:3d}")

# ahora vuelca los vecinos en la hoja: tiles 118..130, 155..165, 170..180,
# 190..200, 200..212, 218..226, 224..232, 238..256
def volcar_hoja(rango, nombre):
    print(f"\n=== HOJA {nombre} tiles {rango[0]}..{rango[1]} (grid 64) ===")
    # imprime cada tile como mini 8x8 en dos filas apiladas
    idxs = list(range(rango[0], min(rango[1] + 1, 1536)))
    for i0 in range(0, len(idxs), 8):
        grupo = idxs[i0:i0 + 8]
        print("tiles: " + " ".join(f"{i:4d}" for i in grupo))
        for y in range(8):
            lin = ""
            for i in grupo:
                t = tile(i)
                lin += "".join(".123"[v] for v in t[y]) + "|"
            print("   " + lin)


volcar_hoja((118, 131), "F/I izquierda")
volcar_hoja((155, 166), "abajo I")
volcar_hoja((170, 180), "N/L")
volcar_hoja((190, 200), "E/L")
volcar_hoja((200, 212), "T/S abajo")
volcar_hoja((218, 228), "S/E")
volcar_hoja((240, 255), "F..T arriba abajo")
