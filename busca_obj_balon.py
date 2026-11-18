"""Busca en la WRAM la entrada de objeto del balón.

Para cada frame se conocen (x,y) del balón en pantalla (blob amarillo).  Se
busca en toda la WRAM el par de bytes (x-1, y-1) y (x, y) y se informa de las
direcciones que coinciden de forma sostenida: así se identifica el registro del
balón en la lista de objetos del motor.
"""
import struct
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

CARP = Path(r"R:\Documents\Mesen2\LuaScriptData\fisica2")
PASO = 4 + 131072
AMARILLO = (189, 173, 0)


def pos_balon(fr):
    p = CARP / f"f{fr:05d}.png"
    if not p.exists():
        return None
    im = np.asarray(Image.open(p).convert("RGB"), dtype=np.int16)
    m = ((im[:, :, 0] == AMARILLO[0]) & (im[:, :, 1] == AMARILLO[1])
         & (im[:, :, 2] == AMARILLO[2]))
    ys, xs = np.nonzero(m)
    if len(xs) == 0 or len(xs) > 40:
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def main():
    b = (CARP / "wram.bin").read_bytes()
    n = len(b) // PASO
    cont = Counter()
    comprobados = 0
    for i in range(n):
        off = i * PASO
        fr = struct.unpack_from("<I", b, off)[0]
        if fr % 10:
            continue
        pr = pos_balon(fr)
        if pr is None:
            continue
        x0, y0, x1, y1 = pr
        w = np.frombuffer(b, dtype=np.uint8, count=131072, offset=off + 4)
        comprobados += 1
        for a in range(0, 131070):
            if w[a] == x0 and w[a + 1] == y0:
                cont[a] += 1
        print(f"F{fr}: balon en ({x0},{y0})-({x1},{y1})")

    print(f"\n{comprobados} frames comprobados")
    for a, c in cont.most_common(15):
        print(f"  addr {a:04X}  aciertos {c}/{comprobados}  ({100*c/comprobados:.0f}%)")


if __name__ == "__main__":
    main()
