"""Analisis exploratorio del volcado fisica (wram/oam/cgram/ppu por frame).

Uso:  python analiza_fisica.py
Lee  R:\\Documents\\Mesen2\\LuaScriptData\\fisica
"""
import struct
import sys
from pathlib import Path

import numpy as np

CARP = Path(r"R:\Documents\Mesen2\LuaScriptData\fisica")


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


def main():
    fr, w = lee_bin("wram.bin", 8192)
    fo, oam = lee_bin("oam.bin", 544)
    print(f"frames: {len(fr)}  {fr[0]}..{fr[-1]}")
    assert (fr == fo).all()

    # 1) regiones activas
    cambios = (w[1:] != w[:-1]).sum(axis=0)
    activos = np.where(cambios > 0)[0]
    print(f"bytes que cambian: {len(activos)}  rango ${activos.min():04X}..${activos.max():04X}")
    # histograma por pagina de 256
    for pag in range(0, 8192, 256):
        c = cambios[pag:pag + 256]
        n = (c > 0).sum()
        if n:
            print(f"  ${pag:04X}-${pag+255:04X}: {n:3d} bytes  cambio max {c.max():4d}")

    # 2) palabras 16-bit: cuantas cambian y rango
    pal = w[:, 0::2].astype(np.uint16) | (w[:, 1::2].astype(np.uint16) << 8)
    print("\npalabras 16-bit (little endian en pares):")
    inter = []
    for j in range(pal.shape[1]):
        col = pal[:, j]
        if col.min() != col.max():
            inter.append((int((col[1:] != col[:-1]).sum()), j * 2, int(col.min()), int(col.max())))
    inter.sort(reverse=True)
    for n, a, lo, hi in inter[:40]:
        print(f"  ${a:04X}: cambios={n:4d}  {lo:5d}..{hi:5d}")

    # 3) la pelota conocida: $0110 X, $0112 Y
    if False:
        pass
    x = pal[:, 0x110 // 2].astype(np.int64)
    y = pal[:, 0x112 // 2].astype(np.int64)
    print("\n$0110/$0112 (primeros 60):")
    for i in range(0, min(60, len(fr))):
        print(f"  F{fr[i]}  x={x[i]:5d} y={y[i]:5d}")

    # 4) OAM: cuantos sprites vivos y donde
    print("\nOAM: primeros frames, sprites con y<224")
    for i in (0, 30, 60, 90):
        o = oam[i]
        vivos = []
        for s in range(128):
            sy = o[s * 4]
            sx = o[s * 4 + 1]
            tile = o[s * 4 + 2]
            at = o[s * 4 + 3]
            if sy < 224:
                vivos.append((s, sx, sy, tile, at))
        print(f"  F{fr[i]}: {len(vivos)} sprites: {vivos[:8]}")


if __name__ == "__main__":
    main()
