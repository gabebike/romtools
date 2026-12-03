"""Calibra y16 -> fila de pantalla con los PNG de bote (mismo run, verificado).

Para varios b_*.png:
  1. linea(s) de pista: filas con muchos pixels blancos (lineas de pista puras);
  2. balon: pixels que cumplen la regla de deteccion (b<70, g>150, r>150) - area;
  3. y16/z del mismo frame desde traza2.bin;
  4. A6 = y16 - z - fila_balon.
"""
import collections
import struct
from pathlib import Path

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


# muestreo de PNGs de bote repartidos por la traza
pngs = sorted(DIR3.glob("b_*.png"))
muestra = pngs[:: max(1, len(pngs) // 12)][:12]
print(f"pngs de bote: {len(pngs)}  muestra: {len(muestra)}")

a6s = []
lineas_ref = collections.Counter()
for p in muestra:
    fr = int(p.stem.split("_")[1])
    img = Image.open(p).convert("RGB")
    w, h = img.size
    px = img.load()

    # filas con muchisimos blancos (lineas de pista) - umbral relativo
    filas_blancas = []
    for y in range(h):
        c = sum(1 for x in range(w)
                if px[x, y][0] > 200 and px[x, y][1] > 200 and px[x, y][2] > 200)
        if c > w * 0.30:
            filas_blancas.append((y, c))

    # balon: regla de deteccion
    ball = [(x, y) for y in range(h) for x in range(w)
            if px[x, y][2] < 70 and px[x, y][1] > 150 and px[x, y][0] > 150]
    # filtrar por agrupamiento (area 4..22)
    if ball:
        cx = sum(b[0] for b in ball) // len(ball)
        cy = sum(b[1] for b in ball) // len(ball)
        cerc = [b for b in ball if abs(b[0] - cx) <= 6 and abs(b[1] - cy) <= 6]
        by = sum(b[1] for b in cerc) // len(cerc)
        bx = sum(b[0] for b in cerc) // len(cerc)
    else:
        bx = by = None

    w3 = wram(fr)
    y16 = (w3[O_YH] << 8) | w3[O_Y]
    x16 = (w3[O_XH] << 8) | w3[O_X]
    z = w3[O_Z]

    if by is not None and y16:
        a6 = y16 - z - by
        a6s.append(a6)
    else:
        a6 = None

    bl = [y for y, _ in filas_blancas]
    print(f"{p.name} fr={fr} img={w}x{h} y16={y16} x16={x16} z={z} "
          f"balon=({bx},{by}) A6={a6} filas_blancas={bl[:10]}")

if a6s:
    print(f"\nA6 muestras: {sorted(a6s)}")
    print(f"A6 moda: {collections.Counter(a6s).most_common(3)}")
