# busca_celda2.py - Caza de tiles con sondas fuertes (celdas con tinta) + shifts.
#
# Colores: fila22 = buffer 182..189, fila23 = 190..197, fila24 (subrayado)
# = 198..205  (deducidos de la tira fb_llam_tira.png + blancos por fila).
# 1) tinta por celda 8..23 en fila22 y fila23
# 2) sweep de offsets VRAM (stride 32 y 16) con shifts x(-8..8) y(-2..2)
#    sobre las celdas de mas tinta, IoU con guarda de tinta minima
# 3) cruza sondas: mismo (stride, base, shift) debe valer para varias
from pathlib import Path
import numpy as np

c = Path(r"R:\Documents\Mesen2\LuaScriptData\fuerza_llam9")

llam = np.frombuffer((c / "vram_llam.bin").read_bytes(), dtype=np.uint8)
raw = (c / "scr_llam.bin").read_bytes()
buf = np.frombuffer(raw, dtype="<u4").reshape(239, 256)
B = np.dstack([(buf >> 16) & 0xFF, (buf >> 8) & 0xFF, buf & 0xFF]).astype(np.int16)

r, g, b = B[:, :, 0], B[:, :, 1], B[:, :, 2]
INK = ((r > 170) & (g > 170) & (b > 170)) | \
      ((r >= 20) & (r <= 75) & (g <= 45) & (b <= 45))

mapa22 = [124, 125, 174, 242, 243, 244, 245, 122, 0, 0, 221, 222, 176, 194, 195, 196]
mapa23 = [159, 246, 247, 248, 249, 250, 251, 189, 252, 0, 227, 228, 204, 205, 206, 207]
mapa24 = [168] + [169] * 14 + [168]

# ---- 1. tinta por celda ----
print("tinta por celda fila22 (y182..190):")
tinta22 = []
for i in range(16):
    col = 8 + i
    x0 = col * 8
    n = int(INK[182:190, x0:x0 + 8].sum())
    tinta22.append(n)
    print(f"  col{col} tile{mapa22[i]:3d} x{x0:3d}: {n}")
print("tinta por celda fila23 (y190..198):")
tinta23 = []
for i in range(16):
    col = 8 + i
    x0 = col * 8
    n = int(INK[190:198, x0:x0 + 8].sum())
    tinta23.append(n)
    print(f"  col{col} tile{mapa23[i]:3d} x{x0:3d}: {n}")

# ---- 2. sweep ----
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


def iou(a, bb):
    u = (a | bb).sum()
    if u == 0:
        return 0.0
    return (a & bb).sum() / u


# sondas: (tile, fila_y, celda_x) de las celdas con mas tinta y sin flips
sondas = [
    (243, 182, 96),   # col12 fila22
    (244, 182, 104),  # col13
    (245, 182, 112),  # col14
    (249, 190, 96),   # col12 fila23
    (227, 190, 144),  # col18 fila23
]

MIN_INK = 6
res = {}   # (stride, base, xs, ys) -> lista IoUs

for stride in (32, 16):
    n_off = len(llam) // stride
    for k in range(n_off):
        off = k * stride
        m = mask_tile(off, stride)
        if m is None or int(m.sum()) < MIN_INK:
            continue
        for tile, fy, fx in sondas:
            # target con shifts
            for ys in (-2, -1, 0, 1, 2):
                for xs in (-8, -6, -4, -2, 0, 2, 4, 6, 8):
                    t = INK[fy + ys:fy + ys + 8, fx + xs:fx + xs + 8]
                    if int(t.sum()) < MIN_INK:
                        continue
                    s = iou(m, t)
                    if s >= 0.70:
                        base = off - tile * stride
                        key = (stride, base, xs, ys)
                        res.setdefault(key, []).append((s, tile))

# ---- 3. cruce: bases con >=3 sondas ----
orden = sorted(res.items(), key=lambda kv: (-len(kv[1]),
                                            -max(s for s, _ in kv[1])))
print("\ncruces (stride, base, xs, ys) con >=2 sondas:")
for (st, ba, xs, ys), lst in orden[:25]:
    if len(lst) < 2:
        break
    media = sum(s for s, _ in lst) / len(lst)
    print(f"  stride={st} base=0x{ba:04X} xs={xs:+d} ys={ys:+d} "
          f"sondas={len(lst)} media={media:.3f} "
          f"{[(t, round(s, 2)) for s, t in lst]}")
