# decod_filas.py - Decodifica las filas 1-3 y 14-16 del mapa 0xD000 en dumps
# FL13 (texto que cambia durante la demo) para ver si contiene glifos nuevos.
from pathlib import Path
import numpy as np

d = Path(r"K:\Documents\Mesen2\LuaScriptData\fl13_cosecha")
c = Path(r"K:\Documents\Mesen2\LuaScriptData\fuerza_llam9")

# CGRAM de la escena de juego (usar la del llam, pal0 del texto)
raw = (c / "pal_llam.bin").read_bytes() if (c / "pal_llam.bin").exists() else None
if raw is None:
    # buscar cualquier pal_*.bin
    pals = list(c.glob("pal_*.bin"))
    raw = pals[0].read_bytes()
CG = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 2)

def color8(i):
    """i = índice color SNES 5-bit x2 bytes little endian."""
    v = int(CG[i][0]) | (int(CG[i][1]) << 8)
    r5, g5, b5 = v & 31, (v >> 5) & 31, (v >> 10) & 31
    conv = lambda x: (x << 3) | (x >> 2)
    return (conv(r5), conv(g5), conv(b5))

def tile_idx(V, idx):
    off = 0xA000 + idx * 16
    return V[off:off + 16]

def decod_fila(V, fila, ncols=32):
    """Devuelve matriz (8, ncols*8) de valores 0..3 con atributo de paleta
    fusionado como valor+pal*4 (solo para pal0 usamos valor crudo)."""
    out = np.zeros((8, ncols * 8), dtype=np.uint8)
    pal_of = np.zeros((8, ncols * 8), dtype=np.uint8)
    off = 0xD000 + fila * 64
    for c in range(ncols):
        t, a = int(V[off + c * 2]), int(V[off + c * 2 + 1])
        tile = t | ((a & 3) << 8)
        pal = (a >> 2) & 7
        hflip, vflip = a & 0x40, a & 0x80
        d = tile_idx(V, tile)
        m = np.zeros((8, 8), dtype=np.uint8)
        for y in range(8):
            lo, hi = d[y * 2], d[y * 2 + 1]
            for x in range(8):
                bit = 7 - x
                m[y, x] = ((lo >> bit) & 1) | (((hi >> bit) & 1) << 1)
        if vflip:
            m = m[::-1]
        if hflip:
            m = m[:, ::-1]
        out[:, c * 8:(c + 1) * 8] = m
        pal_of[:, c * 8:(c + 1) * 8] = pal
    return out, pal_of


def pinta(V, filas, etiqueta):
    print(f"--- {etiqueta} ---")
    for fila in filas:
        m, pal = decod_fila(V, fila)
        if not (m > 0).any():
            continue
        print(f" fila{fila}:")
        for y in range(8):
            lin = ""
            for x in range(m.shape[1]):
                v = int(m[y, x])
                if v == 0:
                    lin += "."
                else:
                    # marca pal0 como dígito, otras con letra
                    p = int(pal[y, x])
                    lin += str(v) if p == 0 else "abcdefgh"[min(p, 7)]
            print("   " + lin)


casos = [
    (4896, [0, 1, 2, 3], "filas 1-3 tras cambio f4896"),
    (4848, [13, 14, 15, 16], "filas 14-16 tras cambio f4848"),
    (8352, [29, 30, 31, 32], "filas 30-32 tras cambio f8352"),
]
for f, filas, etiqueta in casos:
    V = np.frombuffer((d / f"vram_{f:04d}.bin").read_bytes(), dtype=np.uint8)
    pinta(V, filas, etiqueta + f" (f{f})")
