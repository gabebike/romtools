# cuan_escritos.py - Cuándo se escriben los tiles del texto (122-252) según
# los dumps FL12 (f180..f1420 cada 4). Determina si la fuente se carga con
# la escena o se compone por llamada.
from pathlib import Path
import numpy as np

d = Path(r"K:\Documents\Mesen2\LuaScriptData\fl12_antes")
frames = sorted(int(p.stem.split("_")[1]) for p in d.glob("vram_*.bin"))

usados = [122, 124, 125, 159, 174, 176, 189, 194, 195, 196, 204, 205, 206, 207,
          221, 222, 227, 228, 242, 243, 244, 245, 246, 247, 248, 249, 250, 251, 252]

# estado final conocido (f1875)
d2 = Path(r"K:\Documents\Mesen2\LuaScriptData\fuerza_llam9")
Vf = np.frombuffer((d2 / "vram_llam.bin").read_bytes(), dtype=np.uint8)


def tb(V, idx):
    off = 0xA000 + idx * 16
    return bytes(V[off:off + 16])


# para cada tile: primer frame donde alcanza su valor final
primer = {}
prev = None
for f in frames:
    V = np.frombuffer((d / f"vram_{f:04d}.bin").read_bytes(), dtype=np.uint8)
    for i in usados:
        if i not in primer and prev is not None:
            if tb(V, i) == tb(Vf, i) and tb(prev, i) != tb(Vf, i):
                primer[i] = f
        elif i not in primer and prev is None:
            if tb(V, i) == tb(Vf, i):
                primer[i] = f  # ya estaba desde el primer dump
    prev = V

print("tile: primer frame con valor final")
for i in sorted(primer, key=lambda x: primer[x]):
    print(f"  tile{i:3d}: f{primer[i]}")
faltan = [i for i in usados if i not in primer]
print(f"nunca alcanzado: {faltan}")
