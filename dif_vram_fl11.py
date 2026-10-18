# dif_vram_fl11.py - Encuentra el frame en que se escriben los tiles del
# texto de llamada (VRAM 0xA000+) y el mapa (0xD000+) durante FL11/FL12.
import sys
from pathlib import Path
import numpy as np

d = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
    r"K:\Documents\Mesen2\LuaScriptData\fl11_pinta")
frames = sorted(int(p.stem.split("_")[1]) for p in d.glob("vram_*.bin"))
print(f"{len(frames)} dumps VRAM: f{frames[0]}..f{frames[-1]}")

prev = None
for f in frames:
    v = np.frombuffer((d / f"vram_{f:04d}.bin").read_bytes(), dtype=np.uint8)
    if prev is not None:
        diff = np.nonzero(v != prevv)[0]
        if len(diff):
            zonas = {}
            for a in diff:
                # agrupa por 0x100
                z = a & ~0xFF
                zonas[z] = zonas.get(z, 0) + 1
            # solo zonas interesantes: tiles 0xA000+, mapa 0xD000+
            inter = {z: n for z, n in zonas.items() if z >= 0xA000}
            if inter:
                top = sorted(inter.items(), key=lambda t: -t[1])[:6]
                print(f"f{f}: {len(diff)} B cambiados; zonas altas: " +
                      ", ".join(f"0x{z:04X}:{n}" for z, n in top))
            else:
                top = sorted(zonas.items(), key=lambda t: -t[1])[:4]
                print(f"f{f}: {len(diff)} B cambiados SOLO bajas: " +
                      ", ".join(f"0x{z:04X}:{n}" for z, n in top))
    prev, prevv = f, v
