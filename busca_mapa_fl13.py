# busca_mapa_fl13.py - Encuentra TODOS los frames donde cambia el mapa
# 0xD000-0xDFFF en la cosecha FL13 (cualquier fila), para localizar
# llamadas que no esten en las filas 22-24.
from pathlib import Path
import numpy as np

d = Path(r"R:\Documents\Mesen2\LuaScriptData\fl13_cosecha")
frames = sorted(int(p.stem.split("_")[1]) for p in d.glob("vram_*.bin"))
print(f"{len(frames)} dumps: f{frames[0]}..f{frames[-1]}")

prev = None
for f in frames:
    V = np.frombuffer((d / f"vram_{f:04d}.bin").read_bytes(), dtype=np.uint8)
    if prev is not None:
        # zona mapa: 0xD000-0xDFFF
        a, b = prevv[0xD000:0xE000], V[0xD000:0xE000]
        diff = np.nonzero(a != b)[0]
        if len(diff):
            filas = sorted({int(x) // 64 for x in diff})
            # primera vez que se activa una fila nueva
            print(f"f{f}: {len(diff)} B en mapa, filas {filas}")
    prev, prevv = f, V
