# busca_piezas_rom.py - Cada glifo de llamada son piezas 8x8 (16 B 2bpp)
# dispersas. Busca en ROM los 16 bytes exactos de cada pieza de "FINAL SET".
from pathlib import Path
import numpy as np

c = Path(r"K:\Documents\Mesen2\LuaScriptData\fuerza_llam9")
rom = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode\mprobe\smash.sfc").read_bytes()
vram = (c / "vram_llam.bin").read_bytes()
V = np.frombuffer(vram, dtype=np.uint8)


def tile_bytes(idx):
    off = 0xA000 + idx * 16
    return bytes(V[off:off + 16])


fila22 = [124, 125, 174, 242, 243, 244, 245, 122, 0, 0, 221, 222, 176, 194, 195, 196]
fila23 = [159, 246, 247, 248, 249, 250, 251, 189, 252, 0, 227, 228, 204, 205, 206, 207]
usados = sorted(set(fila22 + fila23) - {0})

print(f"{len(usados)} tiles distintos usados por FINAL SET: {usados}\n")
print("== busqueda de cada pieza en ROM ==")
for idx in usados:
    tb = tile_bytes(idx)
    if tb == b"\x00" * 16:
        print(f"  tile{idx:3d}: vacio")
        continue
    k = rom.find(tb)
    ubic = []
    while k >= 0 and len(ubic) < 4:
        ubic.append(k)
        k = rom.find(tb, k + 1)
    if ubic:
        print(f"  tile{idx:3d}: " + ", ".join(f"0x{u:06X}" for u in ubic) +
              (f" (+{len(ubic)} mas)" if len(ubic) >= 4 else ""))
    else:
        print(f"  tile{idx:3d}: NO en ROM  ({tb.hex()})")

# Comprueba si las piezas de un mismo glifo son consecutivas en ROM
print("\n== patrones de agrupacion ==")
grupos = {"F": [124, 125, 159, 246], "I": [174, 247], "N": [242, 243, 248, 249],
          "A": [244, 245, 250, 251], "L": [122, 189], "sp": [252],
          "S": [221, 222, 227, 228], "E": [176, 194, 204, 205],
          "T": [195, 196, 206, 207]}
for g, ids in grupos.items():
    pos = []
    for i in ids:
        tb = tile_bytes(i)
        k = rom.find(tb)
        pos.append(k)
    print(f"  {g}: " + ", ".join(("0x%06X" % p if p >= 0 else "NO") for p in pos))
