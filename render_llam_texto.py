# render_llam_texto.py - Renderiza la capa de texto de llamada (2bpp @0xA000)
# y verifica pixel a pixel contra el framebuffer. Tambien saca la hoja de
# glifos 0xA000.. y prueba si los bytes del bloque ROM e144 (38 2F 28 3F
# 1C 1F 07 0F) son indices de tile de F,I,N,A,L,S,E,T.
from pathlib import Path
import numpy as np

c = Path(r"R:\Documents\Mesen2\LuaScriptData\fuerza_llam9")
sal = Path(r"R:\Documents\Proyecto predeterminado\romtools\salidas")
sal.mkdir(exist_ok=True)

llam = np.frombuffer((c / "vram_llam.bin").read_bytes(), dtype=np.uint8)
pre = np.frombuffer((c / "vram_pre.bin").read_bytes(), dtype=np.uint8)
pal = np.frombuffer((c / "pal_llam.bin").read_bytes(), dtype=np.uint8)
raw = (c / "scr_llam.bin").read_bytes()
buf = np.frombuffer(raw, dtype="<u4").reshape(239, 256)
FB = np.dstack([(buf >> 16) & 0xFF, (buf >> 8) & 0xFF, buf & 0xFF]).astype(np.uint8)

BASE_TILE = 0xA000   # bytes VRAM donde viven los tiles 2bpp de la capa
BASE_MAPA = 0xD000   # mapa 32 celdas/fila

# CGRAM -> RGB (conversion Mesen: (v<<3)|(v>>2), verificada contra FB)
def cgram_rgb(i):
    v = int(pal[i * 2]) | (int(pal[i * 2 + 1]) << 8)
    def c(x):
        return ((x & 31) << 3) | ((x & 31) >> 2)
    return np.array([c(v), c(v >> 5), c(v >> 10)], dtype=np.uint8)

print("CGRAM paleta0:", [tuple(cgram_rgb(i)) for i in range(4)])
print("CGRAM paleta4 (subrayado):", [tuple(cgram_rgb(i)) for i in range(16, 20)])

def tile_2bpp(off):
    """devuelve (8,8) indices de color 0..3 del tile en VRAM[off]"""
    b = llam[off:off + 16]
    idx = np.zeros((8, 8), dtype=np.uint8)
    for y in range(8):
        lo, hi = int(b[y * 2]), int(b[y * 2 + 1])
        for x in range(8):
            bit = 7 - x
            idx[y, x] = ((lo >> bit) & 1) | (((hi >> bit) & 1) << 1)
    return idx

def color_tile(off, paleta, hflip=False, vflip=False):
    idx = tile_2bpp(off)
    if hflip:
        idx = idx[:, ::-1]
    if vflip:
        idx = idx[::-1]
    out = np.zeros((8, 8, 3), dtype=np.uint8)
    for p in (1, 2, 3):
        out[idx == p] = cgram_rgb(paleta * 4 + p)
    return out, idx

# ---- 1. render mapa filas 20..26, todas las columnas ----
img = np.zeros((7 * 8, 32 * 8, 3), dtype=np.uint8)
for fy in range(20, 27):
    for col in range(32):
        off = BASE_MAPA + fy * 64 + col * 2
        t = int(llam[off])
        a = int(llam[off + 1])
        t |= ((a & 3) << 8)
        paleta = (a >> 2) & 7
        hflip = bool(a & 0x40)
        vflip = bool(a & 0x80)
        rgb, _ = color_tile(BASE_TILE + t * 16, paleta, hflip, vflip)
        img[(fy - 20) * 8:(fy - 20) * 8 + 8, col * 8:col * 8 + 8] = rgb

try:
    from PIL import Image
    Image.fromarray(img).resize((img.shape[1] * 3, img.shape[0] * 3),
                                Image.NEAREST).save(sal / "capa_texto_llam.png")
    print("PNG -> capa_texto_llam.png")
except Exception as e:
    print("PNG:", e)

# ---- 2. verificacion pixel a pixel contra framebuffer ----
# fila22 del mapa = buffer 182..189, fila23 = 190..197, cols 64..191
recorte_fb = FB[182:198, 64:192]
recorte_render = img[(22 - 20) * 8:(23 - 20) * 8 + 8, 8 * 8:24 * 8]
assert recorte_fb.shape == recorte_render.shape, (recorte_fb.shape, recorte_render.shape)

# el framebuffer tiene escena detras; el render solo texto. comparar SOLO
# donde el render tiene tinta (o donde el fb tiene blanco/sombra)
def mascara_tinta(a):
    r, g, b = a[:, :, 0].astype(int), a[:, :, 1].astype(int), a[:, :, 2].astype(int)
    return (r > 170) & (g > 170) & (b > 170) | ((r >= 20) & (r <= 75) & (g <= 45) & (b <= 45))

tinta_render = np.any(recorte_render > 0, axis=2)
tinta_fb = mascara_tinta(recorte_fb)
iguales = np.all(recorte_render.astype(int) == recorte_fb.astype(int), axis=2)
inter = (tinta_render & tinta_fb).sum()
union = (tinta_render | tinta_fb).sum()
print(f"tinta render={tinta_render.sum()} tinta fb={tinta_fb.sum()} "
      f"IoU={inter/union:.3f} pixeles identicos donde tinta="
      f"{(iguales & tinta_render).sum()}/{tinta_render.sum()}")

# desajustes
malos = tinta_render & ~tinta_fb
print("tinta en render sin tinta en fb:", int(malos.sum()))
malos2 = tinta_fb & ~tinta_render
print("tinta en fb sin tinta en render:", int(malos2.sum()))

# ---- 3. hoja de glifos 0xA000.. (2bpp, paletas 0..7) ----
tiles = []
n_tiles = (0x10000 - BASE_TILE) // 16
grid = 64
alto = (n_tiles + grid - 1) // grid
hoja = np.zeros((alto * 8, grid * 8, 3), dtype=np.uint8)
for t in range(n_tiles):
    fil, col = divmod(t, grid)
    rgb, _ = color_tile(BASE_TILE + t * 16, 0)
    hoja[fil * 8:fil * 8 + 8, col * 8:col * 8 + 8] = rgb
try:
    from PIL import Image
    Image.fromarray(hoja).resize((hoja.shape[1] * 2, hoja.shape[0] * 2),
                                 Image.NEAREST).save(sal / "font_2bpp_paleta0.png")
    print("PNG -> font_2bpp_paleta0.png", hoja.shape)
except Exception as e:
    print(e)

# ---- 4. prueba: ¿los bytes de e144 son indices de tile? ----
cand = [0x38, 0x2F, 0x28, 0x3F, 0x1C, 0x1F, 0x07, 0x0F]
print("\n-- bloques ASCII de los candidatos (paleta 0):")
for t in cand:
    idx = tile_2bpp(BASE_TILE + t * 16)
    print(f"tile {t} ({t:3d}):")
    for y in range(8):
        print("    " + "".join(" .#@X"[min(int(v), 3)] for v in idx[y]))

# tambien los tiles REALES de FINAL SET (fila22)
reales = [124, 125, 174, 242, 243, 244, 245, 122]
print("\n-- tiles reales fila22 col8..15:")
for t in reales:
    idx = tile_2bpp(BASE_TILE + t * 16)
    print(f"tile {t} ({t:3d}):")
    for y in range(8):
        print("    " + "".join(" .#@X"[min(int(v), 3)] for v in idx[y]))
