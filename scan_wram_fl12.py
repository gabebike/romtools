# scan_wram_fl12.py - Escanea diffs consecutivos de WRAM en FL12 para
# localizar cuándo aparece un buffer grande con datos tipo tile (la carga
# de escena f1156-1168 debería dejar 12KB en WRAM si el juego compone ahí).
from pathlib import Path
import numpy as np

d = Path(r"R:\Documents\Mesen2\LuaScriptData\fl12_antes")
frames = sorted(int(p.stem.split("_")[1]) for p in d.glob("wram_*.bin"))
print(f"{len(frames)} dumps WRAM: f{frames[0]}..f{frames[-1]}")

prev = None
for f in frames:
    V = np.frombuffer((d / f"wram_{f:04d}.bin").read_bytes(), dtype=np.uint8)
    if prev is not None:
        diff = np.nonzero(prevv != V)[0]
        if len(diff) >= 64:
            # zonas
            zonas = {}
            for addr in diff:
                z = int(addr) & ~0xFF
                zonas[z] = zonas.get(z, 0) + 1
            grandes = {z: n for z, n in zonas.items() if n >= 32}
            if grandes:
                tot = sum(grandes.values())
                print(f"f{prev:4d}->f{f:4d}: {len(diff):5d} B (grandes {tot}): "
                      + ", ".join(f"7E:{z:04X}:{n}" for z, n in sorted(grandes.items())[:12]))
    prev, prevv = f, V
