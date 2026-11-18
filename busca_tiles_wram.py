# busca_tiles_wram.py - Busca los 29 tiles del texto de llamada en todos
# los dumps de WRAM de FL12 (f180..f1416) para localizar el buffer de
# composición antes del DMA a VRAM (f1160).
from pathlib import Path
import numpy as np

d = Path(r"R:\Documents\Mesen2\LuaScriptData\fl12_antes")
c = Path(r"R:\Documents\Mesen2\LuaScriptData\fuerza_llam9")

Vf = np.frombuffer((c / "vram_llam.bin").read_bytes(), dtype=np.uint8)
usados = [122, 124, 125, 159, 174, 176, 189, 194, 195, 196, 204, 205, 206, 207,
          221, 222, 227, 228, 242, 243, 244, 245, 246, 247, 248, 249, 250, 251, 252]
tiles = {}
for i in usados:
    off = 0xA000 + i * 16
    tiles[i] = bytes(Vf[off:off + 16])

frames = sorted(int(p.stem.split("_")[1]) for p in d.glob("wram_*.bin"))
for f in frames:
    b = np.frombuffer((d / f"wram_{f:04d}.bin").read_bytes(), dtype=np.uint8)
    hits = []
    for i, tb in tiles.items():
        if tb[0] == 0:
            continue
        cand = np.nonzero(b == tb[0])[0]
        for off in cand:
            if off + 16 <= len(b) and bytes(b[off:off + 16]) == tb:
                hits.append((i, int(off)))
                break
    if hits:
        print(f"f{f}: {len(hits)}/29 tiles en WRAM: "
              + ", ".join(f"t{i}@{a:04X}" for i, a in hits[:12]))
