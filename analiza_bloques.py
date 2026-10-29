"""Segunda pasada: estructura de los cuatro bloques $1000/$1100/$1400/$1500."""
import struct
from pathlib import Path

import numpy as np

CARP = Path(r"K:\Documents\Mesen2\LuaScriptData\fisica")


def lee_bin(nombre, tam):
    datos = (CARP / nombre).read_bytes()
    paso = 4 + tam
    n = len(datos) // paso
    frames = np.zeros(n, dtype=np.int64)
    cuerpo = np.zeros((n, tam), dtype=np.uint8)
    for i in range(n):
        off = i * paso
        frames[i] = struct.unpack_from("<I", datos, off)[0]
        cuerpo[i] = np.frombuffer(datos, dtype=np.uint8, count=tam, offset=off + 4)
    return frames, cuerpo


fr, w = lee_bin("wram.bin", 8192)


def palabra(base):
    b = w[:, base:base + 2].astype(np.int64)
    return b[:, 0] | (b[:, 1] << 8)


def palabra_s(base):
    v = palabra(base)
    return np.where(v >= 32768, v - 65536, v)


for base in (0x1000, 0x1100, 0x1400, 0x1500):
    print(f"\n=== bloque ${base:04X} ===")
    campos = []
    for off in range(0, 0x40, 2):
        v = palabra(base + off)
        if v.min() != v.max():
            campos.append((off, v))
    print("  campo   min    max   mediana  cambios  primeros10")
    for off, v in campos:
        med = int(np.median(v))
        n = int((v[1:] != v[:-1]).sum())
        print(f"  +{off:02X}  {v.min():6d} {v.max():6d} {med:7d}  {n:5d}  {list(v[:10])}")
    # bytes sueltos que cambian y no son parte de una palabra cambiante
    bs = [o for o in range(0x40) if w[:, base + o].min() != w[:, base + o].max()
          and not any(off <= o < off + 2 for off, _ in campos)]
    if bs:
        print(f"  bytes sueltos: {[hex(b) for b in bs]}")

# el contador $0140 y $013C
print("\n=== $013C/$0140 ===")
print("$013C", list(palabra(0x13C)[:20]))
print("$0140", list(palabra(0x140)[:20]))
