# busca_tiles_llam.py - Encuentra base+stride de los tiles de la llamada.
#
# Tierra: el framebuffer scr_llam (buffer 256x239; PNG = buffer-7).
#  - texto filas buffer 182..197 (PNG 175..190), celdas x64..191
#  - subrayado: fila mapa 24 -> screen 192..199 -> buffer 199..206
# Busca en VRAM que offset (base + idx*stride) decodifica (2bpp=16B,
# 4bpp=32B, con/sin base) los glyphos que coinciden con los pixeles reales.
from pathlib import Path
import numpy as np

c = Path(r"K:\Documents\Mesen2\LuaScriptData\fuerza_llam9")


def load(n):
    return np.frombuffer((c / n).read_bytes(), dtype=np.uint8)


llam = load("vram_llam.bin")
pal = load("pal_llam.bin")

raw = (c / "scr_llam.bin").read_bytes()
buf = np.frombuffer(raw, dtype="<u4").reshape(239, 256)
B = np.dstack([(buf >> 16) & 0xFF, (buf >> 8) & 0xFF, buf & 0xFF]).astype(np.uint8)

# mascara de "ink" del texto = blanco u oscuro-rojo (sombra) en la banda
def ink_mask(img):
    r, g, b = img[:, :, 0], img[:, :, 1], img[:, :, 2]
    blanco = (r > 180) & (g > 180) & (b > 180)
    sombra = (r >= 20) & (r <= 70) & (g <= 40) & (b <= 40)
    return blanco | sombra


def color(i):
    v = int(pal[i * 2]) | (int(pal[i * 2 + 1]) << 8)
    return ((v & 31) * 8, ((v >> 5) & 31) * 8, ((v >> 10) & 31) * 8)


def decode(off, stride):
    """devuelve (8,8) de indices de color 0..15 en VRAM[off..]"""
    idx = np.zeros((8, 8), dtype=np.uint8)
    if stride == 16:
        p01 = llam[off:off + 16]
        p23 = None
    else:
        p01 = llam[off:off + 16]
        p23 = llam[off + 16:off + 32]
    if len(p01) < 16 or (p23 is not None and len(p23) < 16):
        return None
    for y in range(8):
        lo, hi = int(p01[y * 2]), int(p01[y * 2 + 1])
        if p23 is not None:
            lo2, hi2 = int(p23[y * 2]), int(p23[y * 2 + 1])
        else:
            lo2 = hi2 = 0
        for x in range(8):
            bit = 7 - x
            idx[y, x] = (((lo >> bit) & 1) | (((hi >> bit) & 1) << 1)
                         | (((lo2 >> bit) & 1) << 2) | (((hi2 >> bit) & 1) << 3))
    return idx


def coinciden(off, stride, filas_buf, x0, paleta, umbral=0.75):
    """compara opacos-de-tile vs ink-del-framebuffer en la celda"""
    idx = decode(off, stride)
    if idx is None:
        return 0.0
    y0 = filas_buf
    crop = B[y0:y0 + 8, x0:x0 + 8]
    objetivo = ink_mask(crop)
    opaco = idx > 0
    if opaco.sum() == 0 or objetivo.sum() == 0:
        return 0.0
    inter = (opaco & objetivo).sum()
    uni = (opaco | objetivo).sum()
    return inter / uni


# objetivos: celdas del texto (fila22=buffer183, fila23=buffer191) y
# subrayado (fila24=buffer199) con sus tiles del mapa
mapa22 = [124, 125, 174, 242, 243, 244, 245, 122, 0, 0, 221, 222, 176, 194, 195, 196]
mapa23 = [159, 246, 247, 248, 249, 250, 251, 189, 252, 0, 227, 228, 204, 205, 206, 207]

mejores = []
# dos hipotesis de fila (calibracion +/-7): texto en buffer175 o 182;
# subrayado en 191 o 198
for stride in (16, 32):
    for base in range(0, 0x8000, 16):
        probes = [
            (174, (175, 176, 182, 183), 80),   # col10 fila22
            (243, (175, 176, 182, 183), 96),   # col12 fila22
            (227, (183, 184, 190, 191), 144),  # col18 fila23
            (169, (191, 192, 198, 199), 80),   # subrayado fila24
        ]
        puntuacion = []
        ok = True
        for tile, ys, x in probes:
            off = base + tile * stride
            if off + stride > len(llam):
                ok = False
                break
            puntuacion.append(max(coinciden(off, stride, y, x, 0)
                                  for y in ys))
        if not ok:
            continue
        media = sum(puntuacion) / len(puntuacion)
        mejores.append((media, stride, base, puntuacion))

mejores.sort(reverse=True)
print("top 12 (media, stride, base, probes):")
for m, s, b, p in mejores[:12]:
    print(f"  {m:.3f}  stride={s} base=0x{b:04X} {['%.2f' % x for x in p]}")
