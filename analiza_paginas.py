"""Tercera pasada: paginas $0500/$0600/$0700/$0800 y correlacion con la OAM."""
import struct
from pathlib import Path

import numpy as np

CARP = Path(r"R:\Documents\Mesen2\LuaScriptData\fisica")
datos = (CARP / "wram.bin").read_bytes()
paso = 4 + 8192
n = len(datos) // paso
frames = np.zeros(n, dtype=np.int64)
w = np.zeros((n, 8192), dtype=np.uint8)
for i in range(n):
    off = i * paso
    frames[i] = struct.unpack_from("<I", datos, off)[0]
    w[i] = np.frombuffer(datos, dtype=np.uint8, count=8192, offset=off + 4)


def palabra(base):
    b = w[:, base:base + 2].astype(np.int64)
    v = b[:, 0] | (b[:, 1] << 8)
    return np.where(v >= 32768, v - 65536, v)


for pag in (0x0500, 0x0600, 0x0700, 0x0800):
    print(f"\n########## pagina ${pag:04X} ##########")
    for off in range(0, 0x100, 2):
        v = palabra(pag + off)
        if v.min() == v.max():
            continue
        print(f"  +{off:02X} min={v.min():6d} max={v.max():6d} med={int(np.median(v)):6d} "
              f"primeros={list(v[:14])}")
