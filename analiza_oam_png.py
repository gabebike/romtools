"""Cruza la OAM con el PNG del mismo frame: que sprite es la pelota.

Para cada sprite vivo imprime el color medio de su caja en la imagen.
"""
import struct
from pathlib import Path

import numpy as np
from PIL import Image

CARP = Path(r"K:\Documents\Mesen2\LuaScriptData\fisica")
datos = (CARP / "oam.bin").read_bytes()
paso = 4 + 544
n = len(datos) // paso
frames = np.zeros(n, dtype=np.int64)
oam = np.zeros((n, 544), dtype=np.uint8)
for i in range(n):
    off = i * paso
    frames[i] = struct.unpack_from("<I", datos, off)[0]
    oam[i] = np.frombuffer(datos, dtype=np.uint8, count=544, offset=off + 4)


def sprites(i):
    o = oam[i]
    alta = o[512:544]
    sal = []
    for s in range(128):
        g, k = s // 4, s % 4
        x = int(o[s * 4]) | ((int(alta[g]) >> k) & 1) << 8
        y = int(o[s * 4 + 1])
        if y < 224 and x < 256:
            sal.append((s, x, y, int(o[s * 4 + 2]), int(o[s * 4 + 3])))
    return sal


for nombre in ("f02300.png", "f02450.png", "f02900.png"):
    emu = int(nombre[1:6]) - 1
    i = int(np.where(frames == emu)[0][0])
    img = np.asarray(Image.open(CARP / nombre).convert("RGB"), dtype=np.int16)
    print(f"\n=== {nombre} (emu {emu}) {img.shape} ===")
    for s, x, y, t, a in sprites(i):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(256, x + 16), min(224, y + 16)
        if x1 <= x0 or y1 <= y0:
            print(f"  slot {s:3d} ({x:3d},{y:3d}) tile {t:3d} FUERA")
            continue
        reg = img[y0:y1, x0:x1]
        # cuantos pixeles "claros" (suma > 600) y color medio de los no-fondo
        brillo = reg.sum(axis=2)
        claros = int((brillo > 600).sum())
        med = reg.reshape(-1, 3).mean(axis=0).astype(int)
        print(f"  slot {s:3d} ({x:3d},{y:3d}) tile {t:3d} attr {a:02X} "
              f"claros={claros:3d} medio={tuple(med)}")
