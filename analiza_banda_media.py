# analiza_banda_media.py - Estructura de la banda de llamadas medias
# (filas 14-16 del mapa -> PNG 111..134) para NET (f4848) y OUT (f5600).
# Dice: que filas llevan tinta de texto, que filas la subrayada, y los
# colores exactos de cada fila, para poder medir el compuesto igual que
# extraer_llamada hace con la banda inferior (filas 172..).
from pathlib import Path
import numpy as np

fl13 = Path(r"K:\Documents\Mesen2\LuaScriptData\fl13_cosecha")
llam = Path(r"K:\Documents\Mesen2\LuaScriptData\fuerza_llam9")


def carga(ruta):
    return np.frombuffer(ruta.read_bytes(), dtype=np.uint8)


def tile_m(V, i):
    off = 0xA000 + i * 16
    m = np.zeros((8, 8), dtype=np.uint8)
    for y in range(8):
        lo, hi = V[off + y * 2], V[off + y * 2 + 1]
        for x in range(8):
            bit = 7 - x
            m[y, x] = ((lo >> bit) & 1) | (((hi >> bit) & 1) << 1)
    return m


def cgram_rgb(i):
    v = int(pal[i * 2]) | (int(pal[i * 2 + 1]) << 8)
    def c(x):
        return ((x & 31) << 3) | ((x & 31) >> 2)
    return np.array([c(v), c(v >> 5), c(v >> 10)], dtype=np.uint8)


pal = None
p_pal = llam / "pal_llam.bin"
if p_pal.exists():
    pal = carga(p_pal)

for f, nom in ((4848, "NET"), (5600, "OUT")):
    V = carga(fl13 / f"vram_{f:04d}.bin")
    print(f"== f{f} {nom} ==")
    for fila in range(14, 17):
        off = 0xD000 + fila * 64
        filas_png = 8 * fila - 7 + np.arange(8)
        for y in range(8):
            vals = {}
            for col in range(32):
                t, a = int(V[off + col * 2]), int(V[off + col * 2 + 1])
                tile = t | ((a & 3) << 8)
                p = (a >> 2) & 7
                m = tile_m(V, tile)
                if a & 0x80:
                    m = m[::-1]
                if a & 0x40:
                    m = m[:, ::-1]
                for x in range(8):
                    v = int(m[y, x])
                    if v:
                        rgb = (tuple(int(c) for c in cgram_rgb(p * 4 + v))
                               if pal is not None else v)
                        vals[rgb] = vals.get(rgb, 0) + 1
            if vals:
                print(f"  fila_mapa{fila} y{y} PNG{filas_png[y]:3d}: {vals}")
