# busca_fuente_2tiles.py - Los glifos de llamada (15 filas) pueden venir de la
# fuente residente en VRAM partido en dos mitades (fila 0-7 y 8-14) cuyos
# tiles NO son adyacentes en la hoja. Busca mitades sueltas y las combina.
from pathlib import Path
import numpy as np

c = Path(r"R:\Documents\Mesen2\LuaScriptData\fuerza_llam9")
vram = (c / "vram_llam.bin").read_bytes()
V = np.frombuffer(vram, dtype=np.uint8)

raw = (c / "scr_llam.bin").read_bytes()
buf = np.frombuffer(raw, dtype="<u4").reshape(239, 256)
FB = np.dstack([(buf >> 16) & 0xFF, (buf >> 8) & 0xFF, buf & 0xFF]).astype(np.int16)
r, g, b = FB[:, :, 0], FB[:, :, 1], FB[:, :, 2]
WHITE = (r > 170) & (g > 170) & (b > 170)

seg = [(67, 78), (81, 85), (88, 104), (105, 117), (120, 132),
       (146, 158), (161, 172), (175, 189)]
nom = ["F", "I", "N", "A", "L", "S", "E", "T"]
Y0 = 182

NTILES = (0x10000 - 0xA000) // 16
COLS = 64


def tile_masc(idx):
    off = 0xA000 + idx * 16
    d = V[off:off + 16]
    m = np.zeros((8, 8), dtype=bool)
    for y in range(8):
        lo, hi = d[y * 2], d[y * 2 + 1]
        for x in range(8):
            bit = 7 - x
            m[y, x] = bool(((lo >> bit) & 1) | ((hi >> bit) & 1))
    return m


tintas = [tile_masc(i) for i in range(NTILES)]

# pares horizontales (i, i+1) en la misma fila de la hoja -> imagen 8x16
pares = []
for i in range(NTILES - 1):
    tr, tc = divmod(i, COLS)
    if tc < COLS - 1:
        pares.append((i, np.hstack([tintas[i], tintas[i + 1]])))
print(f"{len(pares)} pares horizontales")

glyphs = []
for (x0, x1), nm in zip(seg, nom):
    sub = WHITE[Y0:Y0 + 16, x0:x1]
    filas = np.where(sub.any(axis=1))[0]
    bmp = sub[filas.min():filas.max() + 1]
    cols = np.where(bmp.any(axis=0))[0]
    bmp = bmp[:, cols.min():cols.max() + 1]
    if bmp.shape[0] > 15:
        bmp = bmp[:15]
    glyphs.append((nm, bmp))

print("\n== busqueda por mitades (arriba 8 filas / abajo 7 filas) ==")
for nm, bmp in glyphs:
    h, w = bmp.shape
    top = bmp[:8]            # filas 0-7
    bot = bmp[8:]            # filas 8-14 (7)
    bh = bot.shape[0]
    hits_top = []
    hits_bot = []
    for idx, par in pares:
        for ox in range(0, 17 - w):
            if np.array_equal(par[0:8, ox:ox + w], top):
                hits_top.append((idx, ox))
            if np.array_equal(par[0:bh, ox:ox + w], bot):
                # exigir fila vacia justo debajo (fin del glifo)
                if bh < 8 and not par[bh, ox:ox + w].any():
                    hits_bot.append((idx, ox))
    print(f"  {nm} {w}x{h}: top={len(hits_top)} bot={len(hits_bot)}")
    for t, ox in hits_top[:4]:
        print(f"     top tile{t}+{t+1} ox={ox}")
    for t, ox in hits_bot[:4]:
        print(f"     bot tile{t}+{t+1} ox={ox}")
