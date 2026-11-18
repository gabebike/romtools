# busca_celda.py - Caza el tile real de una celda del texto con shifts.
#
# Celda col10 fila22 ("FINAL SET") en el framebuffer: x=80, y en
# {175..184} (calibracion +/-7 incierta).  Barre TODOS los offsets de
# VRAM (stride 16 y 32) y shifts x/y, con IoU entre la mascara opaca
# del tile y la mascara de ink (blanco/sombra) del framebuffer.
from pathlib import Path
import numpy as np

c = Path(r"R:\Documents\Mesen2\LuaScriptData\fuerza_llam9")

llam = np.frombuffer((c / "vram_llam.bin").read_bytes(), dtype=np.uint8)
raw = (c / "scr_llam.bin").read_bytes()
buf = np.frombuffer(raw, dtype="<u4").reshape(239, 256)
B = np.dstack([(buf >> 16) & 0xFF, (buf >> 8) & 0xFF, buf & 0xFF]).astype(np.int16)

r, g, b = B[:, :, 0], B[:, :, 1], B[:, :, 2]
INK = ((r > 180) & (g > 180) & (b > 180)) | ((r >= 20) & (r <= 70) & (g <= 40) & (b <= 40))

# celda: x 80..87, y candidatos 175..184
objetivos = {}
for y in range(174, 186):
    objetivos[y] = INK[y:y + 8, 80:88]

TOP = []


def iou(a, bb):
    u = (a | bb).sum()
    if u == 0:
        return 0.0
    return (a & bb).sum() / u


def mask_tile(off, stride):
    if off + stride > len(llam):
        return None
    p01 = llam[off:off + 16]
    if stride == 32:
        p23 = llam[off + 16:off + 32]
    else:
        p23 = None
    m = np.zeros((8, 8), dtype=bool)
    for y in range(8):
        lo, hi = int(p01[y * 2]), int(p01[y * 2 + 1])
        if p23 is not None:
            lo2, hi2 = int(p23[y * 2]), int(p23[y * 2 + 1])
        else:
            lo2 = hi2 = 0
        for x in range(8):
            bit = 7 - x
            p = (((lo >> bit) & 1) | (((hi >> bit) & 1) << 1)
                 | (((lo2 >> bit) & 1) << 2) | (((hi2 >> bit) & 1) << 3))
            if p:
                m[y, x] = True
    return m


for stride in (32, 16):
    for off in range(0, len(llam) - stride, 16):
        m = mask_tile(off, stride)
        if m is None or not m.any():
            continue
        for y, t in objetivos.items():
            if not t.any():
                continue
            s = iou(m, t)
            if s >= 0.60:
                TOP.append((s, stride, off, y))

TOP.sort(reverse=True)
vistos = []
print("top matches (IoU>=0.60):")
for s, st, off, y in TOP[:40]:
    print(f"  IoU={s:.3f} stride={st} VRAM_off=0x{off:04X} fby={y}")
    if len(vistos) >= 12:
        break
