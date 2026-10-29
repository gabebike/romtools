"""Volcado de la zona $0590-$05C0 (buffer de objetos) en frames muestreados."""
import struct
from pathlib import Path

import numpy as np
from PIL import Image

CARP = Path(r"K:\Documents\Mesen2\LuaScriptData\fisica2")
PASO = 4 + 131072
AMARILLO = (189, 173, 0)
A0, A1 = 0x590, 0x5C0


def balon(w, fr):
    p = CARP / f"f{fr:05d}.png"
    if not p.exists():
        return None
    im = np.asarray(Image.open(p).convert("RGB"), dtype=np.int16)
    m = ((im[:, :, 0] == AMARILLO[0]) & (im[:, :, 1] == AMARILLO[1])
         & (im[:, :, 2] == AMARILLO[2]))
    ys, xs = np.nonzero(m)
    if len(xs) == 0 or len(xs) > 40:
        return None
    return int(xs.min()) - 2, int(ys.min()) - 2


def main():
    b = (CARP / "wram.bin").read_bytes()
    n = len(b) // PASO
    for i in range(n):
        off = i * PASO
        fr = struct.unpack_from("<I", b, off)[0]
        if fr % 5:
            continue
        w = np.frombuffer(b, dtype=np.uint8, count=131072, offset=off + 4)
        bl = balon(w, fr)
        fila = " ".join(f"{int(w[a]):3d}" for a in range(A0, A1))
        print(f"F{fr} balon={str(bl):12s} | {fila}")


if __name__ == "__main__":
    main()
