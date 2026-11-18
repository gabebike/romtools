# busca_fuente_vram.py - Busca los glifos de "FINAL SET" entre los tiles 2bpp
# residentes de VRAM (0xA000..0x10000). Si estan, la fuente del juego es
# directamente extraible para el clon sin decodificar ROM.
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


def tile2bpp(idx):
    """Devuelve tile 8x8 como matriz de valores 0..3 (2bpp little-endian SNES)."""
    off = 0xA000 + idx * 16
    d = V[off:off + 16]
    m = np.zeros((8, 8), dtype=np.uint8)
    for y in range(8):
        lo, hi = d[y * 2], d[y * 2 + 1]
        for x in range(8):
            bit = 7 - x
            m[y, x] = ((lo >> bit) & 1) | (((hi >> bit) & 1) << 1)
    return m


# hoja: 64 tiles por fila (como font_2bpp_paleta0.png)
COLS = 64
NTILES = (0x10000 - 0xA000) // 16
print(f"{NTILES} tiles 2bpp en VRAM 0xA000+")

# reconstruye bloques 16x16 (2x2 tiles) y busca el glifo en cualquier offset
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

# precarga tiles binarios (valor>0 = tinta) y "con sombra" (valor>=1 incluye rojo)
tintas = [tile2bpp(i) > 0 for i in range(NTILES)]

print("\n== busqueda de glifo blanco como sub-ventana de bloques 2x2 tiles ==")
for nm, bmp in glyphs:
    h, w = bmp.shape
    encontrada = None
    for tr in range(0, NTILES // COLS - 1):
        for tc in range(0, COLS - 1):
            ids = [tr * COLS + tc, tr * COLS + tc + 1,
                   (tr + 1) * COLS + tc, (tr + 1) * COLS + tc + 1]
            blk = np.zeros((16, 16), dtype=bool)
            blk[0:8, 0:8] = tintas[ids[0]]
            blk[0:8, 8:16] = tintas[ids[1]]
            blk[8:16, 0:8] = tintas[ids[2]]
            blk[8:16, 8:16] = tintas[ids[3]]
            for oy in range(0, 17 - h):
                for ox in range(0, 17 - w):
                    if np.array_equal(blk[oy:oy + h, ox:ox + w], bmp):
                        encontrada = (ids, ox, oy)
                        break
                if encontrada:
                    break
            if encontrada:
                break
        if encontrada:
            break
    if encontrada:
        ids, ox, oy = encontrada
        print(f"  {nm} {w}x{h}: tiles {ids} offset ({ox},{oy})")
    else:
        print(f"  {nm} {w}x{h}: NO en bloques 2x2")
