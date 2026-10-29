"""Busca en VRAM el tile del balon y el de la sombra por su patron.

El balon en pantalla es un rombo de 4x4 (filas de 2,4,4,2 px) de color
(189,173,0).  Se decodifican los tiles 4bpp de la VRAM y se buscan patrones
que encajen; luego se comprueba el indice de paleta contra la CGRAM.
"""
from pathlib import Path

import numpy as np

CARP = Path(r"K:\Documents\Mesen2\LuaScriptData\vram_diff")


def color15(c):
    r, g, b = c
    return (r >> 3) | ((g >> 3) << 5) | ((b >> 3) << 10)


def cgram(fr):
    b = (CARP / f"cgram_f{fr:05d}.bin").read_bytes()
    return np.frombuffer(b, dtype="<u2")


def tile(vram, idx, bpp=4):
    """devuelve matriz 8x8 de indices de color"""
    if bpp == 4:
        off = idx * 32
        if off + 32 > len(vram):
            return None
        out = np.zeros((8, 8), dtype=np.uint8)
        for y in range(8):
            p0 = vram[off + y * 2]
            p1 = vram[off + y * 2 + 1]
            p2 = vram[off + 16 + y * 2]
            p3 = vram[off + 16 + y * 2 + 1]
            for x in range(8):
                bit = 7 - x
                out[y, x] = (((p0 >> bit) & 1) | (((p1 >> bit) & 1) << 1)
                             | (((p2 >> bit) & 1) << 2) | (((p3 >> bit) & 1) << 3))
        return out
    return None


def main():
    fr = 2749
    vram = np.frombuffer((CARP / f"vram_f{fr:05d}.bin").read_bytes(), dtype=np.uint8)
    cg = cgram(fr)
    objetivo = color15((189, 173, 0))
    print(f"color del balon en CGRAM: ${objetivo:04X}")
    entradas = [i for i, v in enumerate(cg) if v == objetivo]
    print(f"indices de paleta con ese color: {entradas}  (paletas {[i // 16 for i in entradas]})")

    # patron del balon: 12 px de un mismo indice en filas 2,4,4,2
    formas = []
    for idx in range(0x2000):
        t = tile(vram, idx)
        if t is None:
            continue
        for color in range(1, 16):
            m = (t == color)
            n = int(m.sum())
            if n < 8 or n > 20:
                continue
            ys, xs = np.nonzero(m)
            if ys.max() - ys.min() > 4 or xs.max() - xs.min() > 4:
                continue
            filas = [int(m[y].sum()) for y in range(ys.min(), ys.max() + 1)]
            if filas == [2, 4, 4, 2] or filas == [1, 3, 4, 3, 1] or filas == [4, 4]:
                formas.append((idx, color, tuple(filas), int(xs.min()), int(ys.min())))
    print(f"tiles candidatos (rombo): {len(formas)}")
    for f in formas[:25]:
        idx, color, filas, x0, y0 = f
        pal = entradas[0] if entradas else None
        idxpal = (idx, color)
        print(f"  tile ${idx:04X} color={color} filas={filas} en ({x0},{y0})")

    # volcar los 6 primeros como texto
    for idx, color, filas, x0, y0 in formas[:12]:
        t = tile(vram, idx)
        print(f"\ntile ${idx:04X} color {color}:")
        for y in range(8):
            print("   " + "".join("#" if t[y, x] == color else "." for x in range(8)))


if __name__ == "__main__":
    main()
