"""Clasifica la vista de cada PNG de bote (recta vs rotada) y calibra A6.

Para cada b_*.png:
  - max_racha: maxima racha horizontal de pixels blancos puros (255,255,255)
    -> en la vista recta las lineas de pista dan rachas largas; en la rotada no;
  - balon: blob contiguo de la regla (b<70, g>150, r>150), area 4..22;
  - A6 = y16 - z - fila_balon (desde traza2.bin, mismo run verificado).

Salida: histograma de vistas, distribucion temporal, A6 por vista.
"""
import collections
import struct
from pathlib import Path

import numpy as np
from PIL import Image

T2 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs2\traza2.bin")
DIR3 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs3")
REG = 4 + 1088 + 1
W0 = 0x1000
O_X, O_XH = 0x142B - W0, 0x142C - W0
O_Y, O_YH = 0x142F - W0, 0x1430 - W0
O_Z = 0x1433 - W0

d2 = T2.read_bytes()
n2 = len(d2) // REG


def wram(fr):
    i = fr - 2149
    return d2[i * REG + 4: i * REG + 4 + 1088]


def blob_balon(arr):
    """Blob contiguo de la regla del balon, area 4..22."""
    from scipy import ndimage
    m = (arr[:, :, 2] < 70) & (arr[:, :, 1] > 150) & (arr[:, :, 0] > 150)
    lab, n = ndimage.label(m, structure=np.ones((3, 3), int))
    mejor = None
    for k in range(1, n + 1):
        ys, xs = np.nonzero(lab == k)
        area = len(ys)
        if 4 <= area <= 22 and (mejor is None or area > mejor[0]):
            mejor = (area, xs.mean(), ys.mean())
    if not mejor:
        return None
    return mejor[1], mejor[2], mejor[0]


def racha_blanca(arr):
    """Maxima racha horizontal de blancos puros (linea de pista)."""
    m = (arr[:, :, 0] > 248) & (arr[:, :, 1] > 248) & (arr[:, :, 2] > 248)
    mejor = 0
    for y in range(m.shape[0]):
        fila = m[y].astype(np.int8)
        d = np.diff(np.concatenate(([0], fila, [0])))
        inicios = np.nonzero(d == 1)[0]
        finales = np.nonzero(d == -1)[0]
        if len(inicios):
            r = int((finales - inicios).max())
            if r > mejor:
                mejor = r
    return mejor


pngs = sorted(DIR3.glob("b_*.png"))
print(f"pngs: {len(pngs)}")

vistas = collections.Counter()
a6_recta, a6_otra = [], []
temporal = []  # (frame, vista)
ejemplo_diagonal = []
for i, p in enumerate(pngs):
    fr = int(p.stem.split("_")[1])
    arr = np.asarray(Image.open(p).convert("RGB"))
    racha = racha_blanca(arr)
    vista = "recta" if racha >= 80 else "rotada"
    vistas[vista] += 1
    temporal.append((fr, vista))
    if vista == "rotada" and len(ejemplo_diagonal) < 6:
        ejemplo_diagonal.append((fr, racha))

    w3 = wram(fr)
    y16 = (w3[O_YH] << 8) | w3[O_Y]
    z = w3[O_Z]
    b = blob_balon(arr)
    if b and y16:
        a6 = y16 - z - b[1]
        (a6_recta if vista == "recta" else a6_otra).append(round(a6, 1))
    if i % 500 == 0:
        print(f"  ...{i}")

print(f"\nvistas: {dict(vistas)}")
print(f"ejemplos rotada (fr, racha): {ejemplo_diagonal}")

if a6_recta:
    c = collections.Counter(round(v) for v in a6_recta)
    print(f"\nA6 vista recta (n={len(a6_recta)}): {c.most_common(8)}")
if a6_otra:
    c = collections.Counter(round(v) for v in a6_otra)
    print(f"A6 vista rotada (n={len(a6_otra)}): {c.most_common(8)}")

# distribucion temporal de la vista rotada
rot = [fr for fr, v in temporal if v == "rotada"]
if rot:
    print(f"\nrotadas: {len(rot)}  rango {min(rot)}..{max(rot)}")
    # bloques consecutivos
    bloques = []
    ini = prev = rot[0]
    for fr in rot[1:]:
        if fr - prev > 200:
            bloques.append((ini, prev))
            ini = fr
        prev = fr
    bloques.append((ini, prev))
    print(f"bloques ({len(bloques)}): {bloques[:20]}")
