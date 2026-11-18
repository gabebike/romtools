# busca_fuente_8vram.py - Reduce los glifos de "FINAL SET" a 8 filas (fuente
# nativa escalada x1.875) y los busca entre los tiles 2bpp residentes de VRAM.
# Si coinciden, la fuente del clon se extrae directamente de VRAM.
from pathlib import Path
import numpy as np

c = Path(r"R:\Documents\Mesen2\LuaScriptData\fuerza_llam9")
vram = (c / "vram_llam.bin").read_bytes()
assert len(vram) == 0x10000, len(vram)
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

# escalado 15->8: fila fuente j ocupa filas de salida [round(j*1.875) ..]
# tomar la PRIMERA fila de salida de cada fila fuente:
filas8 = [int(np.ceil(j * 15 / 8)) if j else 0 for j in range(8)]
filas8 = []
j = 0
for k in range(8):
    filas8.append(int(round(k * 14 / 7)) if False else j)
    j = int(round((k + 1) * 15 / 8))
filas8 = [0, 2, 3, 5, 7, 9, 11, 13]  # primera fila de cada bloque escalado

glyphs = []
for (x0, x1), nm in zip(seg, nom):
    sub = WHITE[Y0:Y0 + 16, x0:x1]
    filas = np.where(sub.any(axis=1))[0]
    bmp = sub[filas.min():filas.max() + 1]
    cols = np.where(bmp.any(axis=0))[0]
    bmp = bmp[:, cols.min():cols.max() + 1]
    if bmp.shape[0] > 15:
        bmp = bmp[:15]
    glyphs.append((nm, bmp[filas8, :]))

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

print("== glifos 8 filas vs tiles VRAM ==")
for nm, bmp in glyphs:
    h, w = bmp.shape
    hits = []
    # glifos de hasta 8 px: buscan en un tile; mas anchos: en pareja horizontal
    for i, t in enumerate(tintas):
        tr, tc = divmod(i, COLS)
        if w <= 8:
            for oy in range(0, 9 - h):
                for ox in range(0, 9 - w):
                    if np.array_equal(t[oy:oy + h, ox:ox + w], bmp):
                        hits.append((i, ox, oy))
        if tc < COLS - 1:
            par = np.hstack([t, tintas[i + 1]])
            for oy in range(0, 9 - h):
                for ox in range(0, 17 - w):
                    if np.array_equal(par[oy:oy + h, ox:ox + w], bmp):
                        hits.append((i, ox, oy))
        if len(hits) >= 6:
            break
    if hits:
        print(f"  {nm} {w}x{h}: {len(hits)}+ hits; primeros: " +
              ", ".join(f"tile{t}+({ox},{oy})" for t, ox, oy in hits[:6]))
    else:
        print(f"  {nm} {w}x{h}: NO")
