"""¿La cancha se redibuja en la tilemap cada frame? (cámara horneada)

Compara la VRAM de frames consecutivos: si la tilemap ($3000..) cambia,
la cámara/proyección se escribe en la tilemap y no hay scroll de BG.
"""
import numpy as np
from pathlib import Path

CARP = Path(r"K:\Documents\Mesen2\LuaScriptData\vram_diff")
FRAMES = [2746, 2747, 2748, 2749, 2750, 2751, 2752, 2753, 2754]


def main():
    base = np.frombuffer((CARP / f"vram_f{FRAMES[0]:05d}.bin").read_bytes(), dtype=np.uint8)
    print(f"VRAM {len(base)} bytes")
    for f in FRAMES[1:]:
        v = np.frombuffer((CARP / f"vram_f{f:05d}.bin").read_bytes(), dtype=np.uint8)
        d = np.nonzero(v != base)[0]
        print(f"\nF{f}: {len(d)} bytes distintos")
        if len(d) == 0:
            continue
        # agrupar en rangos
        rangos = []
        ini = prev = int(d[0])
        for x in d[1:]:
            x = int(x)
            if x != prev + 1:
                rangos.append((ini, prev))
                ini = x
            prev = x
        rangos.append((ini, prev))
        print("  rangos:", [(hex(a), hex(b)) for a, b in rangos[:12]],
              f"({len(rangos)} rangos)")
        # ¿es la tilemap BG1 ($3000) o chr?
        en_tile = sum(1 for a, b in rangos if 0x3000 <= a < 0x4000)
        print(f"  rangos con inicio en tilemap BG1 $3000-$3FFF: {en_tile}")


if __name__ == "__main__":
    main()
