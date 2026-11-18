"""Qué palabras de $0500-$06FF (matriz de cámara) cambian durante un rally.

Carga los 400 frames de `fisica2/wram.bin` y localiza los bytes dinámicos del
bloque, con sus tramos de cambio.
"""
import struct
from pathlib import Path

import numpy as np

CARP = Path(r"R:\Documents\Mesen2\LuaScriptData\fisica2")
PASO = 4 + 131072


def cargar():
    b = (CARP / "wram.bin").read_bytes()
    n = len(b) // PASO
    frames, W = [], []
    for i in range(n):
        off = i * PASO
        frames.append(struct.unpack_from("<I", b, off)[0])
        W.append(np.frombuffer(b, dtype=np.uint8, count=131072, offset=off + 4))
    return frames, np.stack([w[0x500:0x700] for w in W])


def main():
    frames, A = cargar()
    print(f"frames {frames[0]}..{frames[-1]} ({len(frames)})")
    vary = np.nonzero(A.max(axis=0) != A.min(axis=0))[0]
    print(f"bytes que cambian en 0500-06FF: {len(vary)}")
    print([hex(0x500 + int(x)) for x in vary])
    for a in vary[:48]:
        col = A[:, a].astype(int)
        d = np.nonzero(np.diff(col))[0]
        print(f"{0x500 + a:04X} min {col.min():3d} max {col.max():3d} "
              f"cambios {len(d)} en idx {d[:12].tolist()}")


def volcar(f0, f1, a0=0x500, a1=0x540):
    """imprime palabras del bloque entre dos frames índice"""
    frames, A = cargar()
    for i in range(f0, f1):
        vals = [int(A[i, a]) | (int(A[i, a + 1]) << 8) for a in range(a0 - 0x500, a1 - 0x500, 2)]
        print(frames[i], vals)


if __name__ == "__main__":
    main()
