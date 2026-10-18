# render_glifos_score.py - Renderiza como ASCII-art los glifos unicos de las
# filas 1-3 (HUD) y 14-16 (marcador) del mapa 0xD000 en los dumps FL13,
# aplicando hflip/vflip reales del atributo de cada entrada del mapa.
from pathlib import Path
import numpy as np

d = Path(r"K:\Documents\Mesen2\LuaScriptData\fl13_cosecha")

PARES = [
    (58, 76), (59, 77), (0, 74), (57, 75), (60, 78), (61, 79), (62, 80), (63, 81),
    (64, 82), (65, 83), (66, 84), (67, 85), (68, 86), (69, 87),
    (172, 183), (173, 184), (193, 215), (195, 206), (196, 207), (197, 208),
    (198, 209), (199, 210), (200, 211), (212, 216), (213, 217), (214, 218),
]


def tile_m(V, idx):
    off = 0xA000 + idx * 16
    dd = V[off:off + 16]
    m = np.zeros((8, 8), dtype=np.uint8)
    for y in range(8):
        lo, hi = dd[y * 2], dd[y * 2 + 1]
        for x in range(8):
            bit = 7 - x
            m[y, x] = ((lo >> bit) & 1) | (((hi >> bit) & 1) << 1)
    return m


# indexa por frame: (tile_sup, tile_inf) -> (attr_sup, attr_inf, fila, col, V)
frames = sorted(int(p.stem.split("_")[1]) for p in d.glob("vram_*.bin"))
ocurrencias = {}
for f in frames:
    Vf = np.frombuffer((d / f"vram_{f:04d}.bin").read_bytes(), dtype=np.uint8)
    for fila in (1, 2, 14, 15):
        off = 0xD000 + fila * 64
        base = 0xD000 + (fila + (1 if fila in (1, 14) else -1)) * 64
        for c in range(32):
            t, a = int(Vf[off + c * 2]), int(Vf[off + c * 2 + 1])
            ts = t | ((a & 3) << 8)
            if fila in (1, 14):  # fila superior del par
                t2, a2 = int(Vf[base + c * 2]), int(Vf[base + c * 2 + 1])
                ti = t2 | ((a2 & 3) << 8)
                ocurrencias.setdefault((ts, ti), (a, a2, f, fila, c, Vf))

for (ts, ti) in PARES:
    if ts == 0:
        continue
    if (ts, ti) not in ocurrencias:
        print(f"== tiles {ts}/{ti}: sin ocurrencia ==")
        continue
    a, a2, f, fila, c, V = ocurrencias[(ts, ti)]
    m = np.vstack([tile_m(V, ts), tile_m(V, ti)])
    if a2 & 0x80:  # vflip del tile inferior
        m[8:] = m[8:][::-1]
    if a & 0x80:   # vflip del tile superior
        m[:8] = m[:8][::-1]
    if a2 & 0x40:
        m[8:] = m[8:, ::-1]
    if a & 0x40:
        m[:8] = m[:8, ::-1]
    print(f"\n== tiles {ts}/{ti} (attr {a:02X}/{a2:02X}, f{f} fila{fila} col{c}) ==")
    for row in m:
        print("  " + "".join("#" if v else "." for v in row))
